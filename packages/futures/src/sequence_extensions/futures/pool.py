"""The bounded evaluator: a ``GraphPool`` and its interpreter-exit hook."""

import atexit
import concurrent.futures
import threading
import weakref

from ._internal.binding import PoolBinding
from ._internal.fanout import Fanout
from .node import GraphFuture

__all__ = ["GraphPool"]

# Every GraphPool still alive, so the atexit handler can shut down lazily
# created executors of pools used without ``with``.
LIVE_POOLS = weakref.WeakSet()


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

    @staticmethod
    def shutdown_live_pools() -> None:
        """Idempotently shut down the executors of all live pools (atexit hook)."""
        for pool in list(LIVE_POOLS):
            if pool._executor is not None:
                pool._executor.shutdown(wait=True, cancel_futures=True)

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
        Fanout.cancel_pending(node.future for node in nodes)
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
    def bind_graph(
        self, graph_future: GraphFuture, *, source=None, dispatch: bool = True
    ) -> None:
        """Walk the dependency graph (post-order) and wire every node.

        Delegates to ``PoolBinding.bind_graph``; see that method for
        the cycle-detection, serialization, and claim-only rules.
        """
        PoolBinding.bind_graph(self, graph_future, source=source, dispatch=dispatch)

    def wire_node(self, node: GraphFuture, *, dispatch=True) -> None:
        """Claim ``node`` for this pool and queue it once its dependencies finish.

        Delegates to ``PoolBinding.wire_node``; kept as a method so a
        subclass or test can patch the per-node claim step.
        """
        PoolBinding.wire_node(self, node, dispatch=dispatch)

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
        :meth:`schedule_node`.  The node's current evaluation epoch is passed
        with the run so a stale queued task cannot execute after invalidation.
        """
        executor.submit(node._run, node._epoch)


atexit.register(GraphPool.shutdown_live_pools)
