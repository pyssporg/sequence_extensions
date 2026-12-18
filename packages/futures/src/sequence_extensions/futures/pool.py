"""The bounded evaluator: a ``GraphPool`` and its interpreter-exit hook."""

import atexit
import concurrent.futures
import threading
import weakref
from functools import partial

from ._internal.resolution import Resolution
from ._internal.scheduling import PoolScheduling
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
            a = GraphFuture(fn_1, 5, 4)
            b = GraphFuture(fn_2, a, 4)
            result = pool.result(b)              # -> b's value

    Lifecycle: the executor is created lazily on first use, so the pool works
    with or without the ``with`` statement.  Pools used without ``with`` are
    shut down at interpreter exit by an atexit handler.  Re-entering a pool
    (``__enter__`` twice, including after a previous ``__exit__``) raises
    ``RuntimeError``; ``__exit__`` cancels this pool's pending scheduled
    futures and shuts the executor down.  Reactor-style callbacks (not polling)
    drive scheduling: a ready leaf is submitted as soon as it is reached;
    dependents are submitted when their dependencies complete.  A dependent of
    a dependency that settled with an exception, or was itself cancelled, is
    cancelled rather than submitted.  The executor's worker pool bounds
    concurrency.  A pool owns no node: the same graph can be evaluated by
    another pool without ownership errors.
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
        self._nodes = []  # nodes this pool actually scheduled, in order
        self._node_ids = set()
        # Serializes scheduling and pool lifecycle: public submits, callbacks
        # from completed dependencies, returned-chain scheduling, and shutdown
        # all touch the per-pool scheduling state.
        self._schedule_lock = threading.RLock()
        # One done-callback per pending dependency per node epoch/dep/future.
        self._attached_dep_ids = {}
        # Resolution wait edges keyed by resolution state key, and plain
        # future resolution states (pool-side resolved outcomes).
        self._resolution_waits = {}
        self._plain_resolutions = {}
        # Futures this pool handed to its executor (node, epoch, future), so
        # exit cancels only work this pool scheduled.
        self._scheduled_futures = []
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
        with self._schedule_lock:
            if self._entered:
                raise RuntimeError("GraphPool.__enter__ called more than once")
            self._entered = True
            self._shutdown = False
            self.ensure_executor()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Cancel this pool's pending scheduled futures, then shut the executor down.

        Cancellation is pool-scoped: only futures of nodes *this* pool handed
        to its executor are cancelled, so pools of concurrent flows in one
        process do not interfere.  A node never scheduled by this pool is left
        pending.
        """
        # Do not hold the scheduling lock across executor.shutdown(wait=True):
        # a worker returning a GraphFuture may be waiting for that lock.
        with self._schedule_lock:
            self._shutdown = True
            scheduled = list(self._scheduled_futures)
            executor = self._executor
        for node, epoch, future in scheduled:
            if not future.done():
                future.cancel()
            with node._lock:
                state = node._resolution
                if state is not None and state.epoch != epoch:
                    state = None
                if node._epoch == epoch and node.future is future and not node._started:
                    node._chain_handler = None
                    node._evaluation_pool = None
            if state is not None:
                Resolution.cancel_state(state)
        if executor is not None:
            executor.shutdown(wait=True, cancel_futures=True)
            with self._schedule_lock:
                if self._executor is executor:
                    self._executor = None
        # Return None -> propagate any exception from the ``with`` body.

    # ------------------------------------------------------------ #
    # Public facade
    # ------------------------------------------------------------ #
    def close(self) -> None:
        """Shut down this pool: cancel its pending scheduled work, stop the executor.

        Idempotent and terminal: a closed pool cannot be entered or used
        again.  Equivalent to the context-manager exit, for callers that do
        not use ``with``.
        """
        self.__exit__(None, None, None)
        with self._schedule_lock:
            self._entered = True

    def submit(self, graph_future: GraphFuture) -> concurrent.futures.Future:
        """
        Start or join evaluation of the graph reachable from ``graph_future``.

        Non-blocking: walks declared dependencies post-order from current
        revision/epoch state, schedules ready nodes, and returns a
        ``concurrent.futures.Future`` for the pool-resolved outcome (returned
        futures recursively resolved; distinct from ``graph_future.future``
        when the body returns future work).  A settled node's exception is not
        raised here; cycles raise ``CycleError`` (a ``ValueError``).  A closed
        pool cancels submitted work instead of scheduling anything new.
        """
        return PoolScheduling.submit(self, graph_future)

    def result(self, graph_future: GraphFuture, wait_timeout=None):
        """
        Evaluate the graph reachable from ``graph_future`` and return its result.

        Equivalent to ``submit(graph_future)`` followed by
        ``returned_future.result(timeout=wait_timeout)``.  Returned futures
        are resolved recursively to the final non-future value or failure.
        Blocks until the result is available; ``wait_timeout`` (seconds)
        bounds the wait and raises ``TimeoutError`` on expiry.
        """
        return self.submit(graph_future).result(timeout=wait_timeout)

    # ------------------------------------------------------------ #
    # Scheduling support
    # ------------------------------------------------------------ #
    def schedule_node(self, node: GraphFuture) -> None:
        """Hand a ready ``node`` to this pool's executor (dispatch base method).

        The base method acquires ``_schedule_lock``, settles the node as
        cancelled when the pool is shutting down, ensures the executor exists,
        installs the transient returned-future chain handler, then delegates
        the actual hand-off to :meth:`submit_to_executor`.  The node's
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
        with self._schedule_lock:
            if self._shutdown:
                # Pool is exiting: don't enqueue fresh work; settle as cancelled.
                with node._lock:
                    future = node.future
                if not future.done():
                    future.cancel()
                return
            self.ensure_executor()
            executor = self._executor
            with node._lock:
                epoch = node._epoch
                future = node.future
                node._evaluation_pool = self
                node.set_chain_handler(partial(PoolScheduling.chain_returned, self))
                if id(node) not in self._node_ids:
                    self._node_ids.add(id(node))
                    self._nodes.append(node)
                self._scheduled_futures.append((node, epoch, future))
        try:
            self.submit_to_executor(node, executor)
        except Exception as exc:
            node.settle_exception(exc)
            with node._lock:
                if node._epoch == epoch and node.future is future and not node._started:
                    node._chain_handler = None
                    node._evaluation_pool = None

    def submit_to_executor(self, node: GraphFuture, executor) -> None:
        """Submit ``node.execute`` to ``executor`` (default dispatch hook).

        A subclass overrides this to dispatch work elsewhere (a process, an
        HPC job).  It must settle ``node.future`` exactly once and must not
        raise; an exception it does raise is settled on the node by
        :meth:`schedule_node`.  The node's current evaluation epoch is passed
        with the run so a stale queued task cannot execute after invalidation.
        """
        executor.submit(node.execute, node._epoch)


atexit.register(GraphPool.shutdown_live_pools)
