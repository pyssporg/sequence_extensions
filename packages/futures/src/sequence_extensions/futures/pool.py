"""The bounded evaluator: a ``GraphPool`` and its interpreter-exit hook."""

import atexit
import concurrent.futures
import threading
import weakref

from ._internal.errors import AlreadyBoundError
from ._internal.traversal import reachable_nodes
from .mechanics import cancel_pending
from .node import GraphFuture, dependency_future

__all__ = ["GraphPool"]

# Every GraphPool still alive, so the atexit handler can shut down lazily
# created executors of pools used without ``with``.
LIVE_POOLS = weakref.WeakSet()


def shutdown_live_pools() -> None:
    """Idempotently shut down the executors of all live pools (atexit hook)."""
    for pool in list(LIVE_POOLS):
        if pool._executor is not None:
            pool._executor.shutdown(wait=True, cancel_futures=True)


atexit.register(shutdown_live_pools)


class GraphPool:
    """
    Evaluate a GraphFuture graph with a bounded thread pool.

    Usage::

        with GraphPool(max_workers=4) as pool:
            a = GraphFuture(fn_1, 5, 4)          # leaf, runs immediately
            b = GraphFuture(fn_2, a, 4)          # waits for a
            result = pool.result(b)              # -> b's value

    Lifecycle: the executor is created lazily on first use, so the pool works
    with or without the ``with`` statement.  Pools used without ``with`` are
    shut down at interpreter exit by an atexit handler.  Re-entering a pool
    (``__enter__`` twice, including after a previous ``__exit__``) raises
    ``RuntimeError``; ``__exit__`` cancels this pool's pending nodes and
    shuts the executor down.  Reactor-style callbacks (not polling) drive
    scheduling: a leaf is submitted as soon as it is reached; dependents are
    submitted when their dependencies complete.  A dependent of a dependency
    that settled with an exception, or was itself cancelled, is cancelled
    rather than submitted.  The executor's worker pool bounds concurrency.
    """

    def __init__(self, max_workers: int | None = 16):
        """Create a pool; the executor is created lazily on first use."""
        if max_workers is not None and (
            isinstance(max_workers, bool) or not isinstance(max_workers, int) or max_workers < 1
        ):
            raise ValueError(f"max_workers must be a positive integer or None, got {max_workers!r}")
        self.max_workers = max_workers
        self._executor = None
        self._shutdown = False
        self._entered = False
        self._nodes = []  # every bound node, so __exit__ can cancel stragglers
        self._node_ids = set()
        # Serializes binding and pool lifecycle: public binds, binds from
        # node bodies returning futures, and shutdown all touch _visiting /
        # _nodes / _node_ids.  It is an RLock because wire_node ->
        # schedule_node runs while the binder holds it.
        self._bind_lock = threading.RLock()
        # Pool-level DFS state; protected by _bind_lock.
        self._visiting = set()
        # Dependency ids whose done-callback is already attached, per node id.
        # One callback per dependency is enough; repeated binds must not attach
        # a second one.
        self._attached_dep_ids = {}
        LIVE_POOLS.add(self)

    # ------------------------------------------------------------ #
    # Context manager
    # ------------------------------------------------------------ #
    def ensure_executor(self) -> None:
        """Lazily create the executor so the pool also works outside ``with``."""
        if self._shutdown:
            return
        if self._executor is None:
            self._executor = concurrent.futures.ThreadPoolExecutor(
                max_workers=self.max_workers, thread_name_prefix="graph-worker"
            )

    def __enter__(self) -> "GraphPool":
        """Create the executor and return the pool (rejects ANY re-entry)."""
        with self._bind_lock:
            if self._entered:
                raise RuntimeError("GraphPool.__enter__ called more than once")
            self._entered = True
            self._shutdown = False
            self.ensure_executor()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Cancel this pool's pending nodes, then shut the executor down.

        Cancellation is pool-scoped: only nodes bound to *this* pool
        (``self._nodes``) are cancelled, so pools of concurrent flows in
        one process do not interfere.  A node never bound to any pool is
        left pending — bind nodes through ``pool.result()`` / ``pool.bind()``.
        """
        # Do not hold the bind lock across executor.shutdown(wait=True):
        # a worker returning a GraphFuture may be waiting for that lock.
        with self._bind_lock:
            self._shutdown = True
            nodes = list(self._nodes)
            executor = self._executor
        cancel_pending(node.future for node in nodes)
        if executor is not None:
            executor.shutdown(wait=True, cancel_futures=True)
            with self._bind_lock:
                if self._executor is executor:
                    self._executor = None
        # Return None -> propagate any exception from the ``with`` body.

    # ------------------------------------------------------------ #
    # Public facade
    # ------------------------------------------------------------ #
    def close(self) -> None:
        """Shut down this pool: cancel its pending nodes, stop the executor.

        Idempotent and terminal: a closed pool cannot be entered or used
        again.  Equivalent to the context-manager exit, for callers that do
        not use ``with``.
        """
        self.__exit__(None, None, None)
        with self._bind_lock:
            self._entered = True

    def result(self, graph_future: GraphFuture, wait_timeout=None):
        """
        Evaluate the graph reachable from ``graph_future`` and return its result.

        Blocks until the result is available; ``wait_timeout`` (seconds) bounds
        the wait and raises ``TimeoutError`` on expiry.
        """
        self.bind_graph(graph_future)
        return graph_future.result(wait_timeout=wait_timeout)

    def bind(self, graph_future: GraphFuture, *, dispatch: bool = True) -> None:
        """
        Bind the graph reachable from ``graph_future`` without touching any result.

        With ``dispatch=True`` (the default) this is claim-and-submit: it
        claims every reachable node for this pool, submits every ready leaf,
        and wires the rest for event-driven scheduling; raises ``ValueError``
        on a dependency cycle.  With ``dispatch=False`` it is claim-only: the
        same walk, ownership claim, wiring, and cycle detection, but no
        executor is created and nothing is scheduled.  The nodes are recorded,
        and a later ``bind(graph_future)`` with the default still dispatches them.  A
        pure bind: unlike
        ``result(graph_future, wait_timeout=0)``, it never raises a settled node's own
        exception.
        """
        self.bind_graph(graph_future, dispatch=dispatch)

    # ------------------------------------------------------------ #
    # Scheduling support
    # ------------------------------------------------------------ #
    def wire_node(self, node: GraphFuture, *, dispatch=True) -> None:
        """Claim ``node`` for this pool and queue it once its dependencies finish.

        A node belongs to exactly one pool.  Ownership is checked and claimed
        under the node lock, so two pools binding the same node concurrently
        cannot both win; the loser raises ``AlreadyBoundError``.

        Attaches exactly one done-callback to each still-pending dependency;
        scheduling is level-triggered via ``on_dep_done`` so callbacks are
        never re-attached (no re-entrant recursion).  If there are no pending
        dependencies (including the zero-dependency case), submit immediately.
        ``dispatch`` is threaded through the whole chain, so a claim-only bind
        never schedules the node later from a dependency callback.
        """
        with node._lock:
            if node._bound_pool is not None and node._bound_pool is not self:
                raise AlreadyBoundError("GraphFuture is already bound to another GraphPool")
            if node._bound_pool is None:
                node._bound_pool = self
            node.set_chain_handler(self.bind_returned)
            if node._queued:
                return
            pending = [d for d in node.dependencies if not dependency_future(d).done()]
            if pending:
                attached = self._attached_dep_ids.setdefault(id(node), set())
                for dep in pending:
                    dep_id = id(dep)
                    if dep_id in attached:
                        continue
                    attached.add(dep_id)
                    dependency_future(dep).add_done_callback(
                        lambda _f, n=node, d=dispatch: self.on_dep_done(n, dispatch=d)
                    )
                return
        self.submit_node(node, dispatch=dispatch)

    def on_dep_done(self, node: GraphFuture, *, dispatch=True) -> None:
        """Level-triggered: re-check all dependencies; submit once every one is done."""
        with node._lock:
            if node._queued:
                return
            if not all(dependency_future(d).done() for d in node.dependencies):
                return
        self.submit_node(node, dispatch=dispatch)

    def submit_node(self, node: GraphFuture, *, dispatch=True) -> None:
        """Submit ``node`` unless a dependency failed or was cancelled.

        A node that depends on a failure is not submitted: its own future is
        settled as cancelled, so its body never runs and no exception is
        borrowed.  Lock-guarded and idempotent via ``queued``.  With
        ``dispatch=False`` the node is left unscheduled and still schedulable
        by a later dispatch-enabled bind.
        """
        if not dispatch:
            return
        with node._lock:
            if node._queued:
                return
            node._queued = True
            if node.future.cancelled():
                return
            if node.dependency_failed_or_cancelled():
                node.future.cancel()
                return
        self.schedule_node(node)

    def bind_returned(self, source: GraphFuture, returned: GraphFuture) -> None:
        """Bind a ``GraphFuture`` returned by ``source``'s body into this pool."""
        self.bind_graph(returned, source=source)

    def schedule_node(self, node: GraphFuture) -> None:
        """Hand a ready ``node`` to this pool's executor (dispatch base method).

        The base method acquires ``_bind_lock``, settles the node as
        cancelled when the pool is shutting down, ensures the executor exists,
        then delegates the actual hand-off to :meth:`submit_to_executor`.  The node's
        ``future`` is settled exactly once, and a failure raised by dispatch is
        settled on the node instead of propagating.

        Two subclass hooks make this the supported extension seam, so a pool
        subclass needs no private graph state beyond them:

        - :meth:`ensure_executor` creates the executor and stores it in
          ``self._executor`` (a thread pool by default, a process pool in a
          subclass).
        - :meth:`submit_to_executor` hands the ready node to that executor.  It must
          settle ``node.future`` exactly once and must not raise.
        """
        with self._bind_lock:
            if self._shutdown:
                # Pool is exiting: don't enqueue fresh work; settle as cancelled.
                node.future.cancel()
                return
            self.ensure_executor()
            executor = self._executor
        try:
            self.submit_to_executor(node, executor)
        except Exception as exc:
            node.settle_exception(exc)

    def submit_to_executor(self, node: GraphFuture, executor) -> None:
        """Submit ``node._run`` to ``executor`` (default dispatch hook).

        A subclass overrides this to dispatch work elsewhere (a process, an
        HPC job).  It must settle ``node.future`` exactly once and must not
        raise; an exception it does raise is settled on the node by
        :meth:`schedule_node`.
        """
        executor.submit(node._run)

    def bind_graph(
        self, graph_future: GraphFuture, *, source=None, dispatch: bool = True
    ) -> None:
        """
        Walk the dependency graph (post-order) and wire every node.

        Cycle detection: a node seen again while still being visited (a DFS
        back-edge) means the graph is cyclic, and a ValueError is raised
        instead of deadlocking forever in ``result()``.  ``source`` is the
        node whose body is chaining ``graph_future``; keeping it in the visit set
        catches a node that returns itself.

        All binds on one pool are serialized.  Without this, concurrent
        binds would corrupt the shared ``_visiting`` set (false cycles) and
        append nodes without a common ordering.  A shut-down pool still
        wires nodes so their futures settle as cancelled; it just cannot
        create a new executor.  With ``dispatch=False`` the walk, ownership
        claim, and ``_nodes`` recording stay identical, but no executor is
        created and no node is submitted or cancelled as a straggler.
        """
        with self._bind_lock:
            if dispatch:
                self.ensure_executor()
            visited_nodes = reachable_nodes(
                graph_future, source=source, visiting=self._visiting
            )
            for node in visited_nodes:
                # ``wire_node`` claims the node for this pool under its lock
                # and raises AlreadyBoundError when another pool owns it.
                self.wire_node(node, dispatch=dispatch)
                nid = id(node)
                if nid not in self._node_ids:
                    self._node_ids.add(nid)
                    self._nodes.append(node)
            if dispatch and self._shutdown:
                for node in visited_nodes:
                    if not node.future.done():
                        node.future.cancel()
