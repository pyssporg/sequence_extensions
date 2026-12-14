"""The graph node: one ``GraphFuture`` per function in the dependency DAG."""

import concurrent.futures
import threading

from ._errors import AlreadyBoundError, UnboundNodeError
from ._settlement import settle_exception


def is_dependency(value) -> bool:
    """Return whether ``value`` is a graph dependency.

    A graph node may depend on another graph node (:class:`GraphFuture`) or
    a plain :class:`concurrent.futures.Future`.  Edge construction and
    argument resolution use this predicate; a pool subclass that inspects a
    node's ``dependencies`` can rely on it to identify them.
    """
    return isinstance(value, (GraphFuture, concurrent.futures.Future))


def _dependency_future(dep):
    """The underlying ``concurrent.futures.Future`` of a dependency."""
    return dep.future if isinstance(dep, GraphFuture) else dep


class GraphFuture:
    """
    A small dependency-graph future.

    Build a graph by passing other GraphFuture objects (or plain
    ``concurrent.futures.Future`` values) as arguments::

        a = GraphFuture(fn_1, 5, 4)
        b = GraphFuture(fn_2, a, 4)

    Dependency arguments are replaced with their results by the time the
    function executes.  Scheduling is driven by callbacks from a bounded
    ``ThreadPoolExecutor`` (no polling/scheduler loop).  A function may
    return a GraphFuture or a plain Future; that future is chained onto
    this node so its result becomes this node's result.  A node whose
    dependency has settled with an exception, or was itself cancelled, is
    cancelled instead of submitted, so it never borrows that exception.
    """

    # The declared function and edges are mutable until a pool claims the node,
    # then frozen: changing them after wiring would silently corrupt scheduling.
    _FROZEN_AFTER_BIND = frozenset({"function", "arguments", "dependencies"})

    def __setattr__(self, name, value):
        if name in self._FROZEN_AFTER_BIND and getattr(self, "_bound_pool", None) is not None:
            raise AttributeError(f"{name} is read-only after the node is bound to a pool")
        super().__setattr__(name, value)

    def __init__(self, *args, **kwargs):
        """Create a node; Future values among the arguments become dependencies.

        Both :class:`GraphFuture` and plain :class:`concurrent.futures.Future`
        values are awaited before the function runs, so a node can depend on a
        future produced outside the graph layer.

        The function is normally the first positional argument.  The
        ``GraphFuture(function=fn, args=(...))`` keyword form is also
        accepted.  When a positional function is present, ``function`` and
        ``args`` in ``kwargs`` are ordinary arguments for the node instead
        of constructor keywords — a node may legitimately accept parameters
        with those names.

        The declared function and edges (``function``, ``arguments``,
        ``dependencies``) are read-only once a pool binds the node.
        """
        if args:
            function = args[0]
            positional = args[1:]
        elif "function" in kwargs:
            function = kwargs.pop("function")
            positional = tuple(kwargs.pop("args", ()))
        else:
            raise TypeError("GraphFuture() missing required argument: 'function'")

        self.function = function
        self.name = getattr(function, "__name__", str(function))

        # Keep positional order via integer keys: {0: arg0, 1: arg1, **kwargs}
        self.arguments = {**{i: arg for i, arg in enumerate(positional)}, **kwargs}
        self.dependencies = [x for x in self.arguments.values() if is_dependency(x)]

        self._queued = False
        self.future = concurrent.futures.Future()
        self._pool = None
        # The pool that wired this node (set even while it waits on
        # dependencies, before ``_pool`` exists at submit time).  A node is
        # owned by exactly one pool.
        self._bound_pool = None
        # Guards the check-then-set of ``queued`` and the submit decision so a
        # node is never scheduled twice (and its function never double-runs).
        self._lock = threading.RLock()
        # Dependency ids whose done-callback is already attached to this node.
        # One callback per dependency is enough; repeated binds must not attach
        # a second one.
        self._attached_dep_ids = set()

    # ------------------------------------------------------------ #
    # Introspection
    # ------------------------------------------------------------ #
    def __str__(self):
        """Human-readable one-liner description of this node."""
        return (
            f"[GraphFuture] {hex(id(self))} {self.name} "
            f"done={self.future.done()} queued={self._queued}"
        )

    def __repr__(self):
        """Detailed one-liner description including this node's arguments."""
        return (
            f"[GraphFuture] {hex(id(self))} {self.name} {self.arguments} "
            f"done={self.future.done()} queued={self._queued}"
        )

    def set_name(self, name) -> "GraphFuture":
        """Set a human-readable name for this node; returns ``self`` for chaining."""
        self.name = name
        return self

    # ------------------------------------------------------------ #
    # Result access
    # ------------------------------------------------------------ #
    def result(self, wait_timeout=None):
        """
        Return this node's result, blocking until it is available.

        A node that has not been bound to a ``GraphPool`` raises immediately
        instead of blocking forever: evaluate it with ``pool.result(gf)`` or
        ``pool.bind(gf)`` first.  ``wait_timeout`` (seconds) bounds the wait; on
        expiry a ``TimeoutError`` is raised.  Raises ``CancelledError`` if the
        node was cancelled (directly or because a dependency failed), and
        propagates the node's function exception if it failed.
        """
        if self._bound_pool is None and not self.future.done():
            raise UnboundNodeError(
                "GraphFuture is not bound to a GraphPool; evaluate it with "
                "pool.result(gf) or pool.bind(gf)"
            )
        return self.future.result(timeout=wait_timeout)

    def has_result(self) -> bool:
        """True only when the node completed successfully (done, not cancelled, no exception)."""
        return (
            self.future.done() and not self.future.cancelled() and self.future.exception() is None
        )

    # ------------------------------------------------------------ #
    # Convenience passthroughs to ``self.future`` (Future-like facade)
    # ------------------------------------------------------------ #
    def done(self) -> bool:
        """Convenience passthrough to ``self.future.done()``."""
        return self.future.done()

    def cancelled(self) -> bool:
        """Convenience passthrough to ``self.future.cancelled()``."""
        return self.future.cancelled()

    def exception(self, wait_timeout=None):
        """Convenience passthrough to ``self.future.exception(timeout)``."""
        return self.future.exception(timeout=wait_timeout)

    def add_done_callback(self, fn) -> None:
        """Convenience passthrough to ``self.future.add_done_callback(fn)``."""
        self.future.add_done_callback(fn)

    # ------------------------------------------------------------ #
    # Scheduling (called by the GraphPool)
    # ------------------------------------------------------------ #
    def _wire(self, pool, *, dispatch=True) -> None:
        """
        Claim this node for ``pool`` and queue it once its dependencies are done.

        A node belongs to exactly one pool.  Ownership is checked and claimed
        under the node lock, so two pools binding the same node concurrently
        cannot both win; the loser raises ``AlreadyBoundError``.

        Attaches exactly one done-callback to each still-pending dependency;
        scheduling is level-triggered via ``_on_dep_done`` so callbacks are
        never re-attached (no re-entrant recursion).  If there are no pending
        dependencies (including the zero-dependency case), submit immediately.
        ``dispatch`` is threaded through the whole chain, so a claim-only bind
        never schedules the node later from a dependency callback.
        """
        with self._lock:
            if self._bound_pool is not None and self._bound_pool is not pool:
                raise AlreadyBoundError("GraphFuture is already bound to another GraphPool")
            if self._bound_pool is None:
                self._bound_pool = pool
            if self._queued:
                return
            pending = [d for d in self.dependencies if not _dependency_future(d).done()]
            if pending:
                for dep in pending:
                    dep_id = id(dep)
                    if dep_id in self._attached_dep_ids:
                        continue
                    self._attached_dep_ids.add(dep_id)
                    _dependency_future(dep).add_done_callback(
                        lambda _f, node=self, p=pool, d=dispatch: node._on_dep_done(
                            p, dispatch=d
                        )
                    )
                return
        self._submit(pool, dispatch=dispatch)

    def _on_dep_done(self, pool, *, dispatch=True) -> None:
        """Level-triggered: re-check all dependencies; submit once every one is done."""
        with self._lock:
            if self._queued:
                return
            if not all(_dependency_future(d).done() for d in self.dependencies):
                return
        self._submit(pool, dispatch=dispatch)

    def _dependency_failed_or_cancelled(self) -> bool:
        """True when a dependency settled with an exception or was cancelled."""
        for dependency in self.dependencies:
            future = _dependency_future(dependency)
            if future.cancelled():
                return True
            if future.done() and future.exception() is not None:
                return True
        return False

    def _submit(self, pool, *, dispatch=True) -> None:
        """Submit this node unless a dependency failed or was cancelled.

        A node that depends on a failure is not submitted: its own future is
        settled as cancelled, so its body never runs and no exception is
        borrowed.  Lock-guarded and idempotent via ``queued``.  With
        ``dispatch=False`` the node is left unscheduled and still schedulable
        by a later dispatch-enabled bind; the claim itself already happened in
        ``_wire``.
        """
        if not dispatch:
            return
        with self._lock:
            if self._queued:
                return
            self._queued = True
            if self._dependency_failed_or_cancelled():
                self.future.cancel()
                return
            self._pool = pool
        pool._submit_node(self)

    # ------------------------------------------------------------ #
    # Execution (runs on a pool worker thread)
    # ------------------------------------------------------------ #
    def _settle(self, exc) -> None:
        """Settle this node's future unless it is already done."""
        settle_exception(self.future, exc)

    def _run(self) -> None:
        """Execute this node's function on a worker thread and settle ``future``."""
        if self.future.done():
            # The pool may have cancelled this node after it was queued but
            # before the worker picked it up; do not run side effects then.
            return
        try:
            args, kwargs = self._resolve_arguments()
            result = self.function(*args, **kwargs)

            if isinstance(result, GraphFuture):
                # Chain the inner graph into the pool; forward its result.
                # ``source=self`` keeps the running node in the cycle set,
                # so a node that returns itself (directly or through a
                # dependency) is rejected instead of waiting forever.
                self._pool._bind_graph(result, source=self)
                result.future.add_done_callback(self._forward_result)
            elif isinstance(result, concurrent.futures.Future):
                # A node may return a plain future (e.g. a deferred flow
                # attempt). No worker waits: the callback forwards its result.
                result.add_done_callback(self._forward_result)
            else:
                try:
                    self.future.set_result(result)
                except concurrent.futures.InvalidStateError:
                    # Cancelled at pool exit while the body ran to
                    # completion — the completion is discarded.
                    pass
        except BaseException as e:
            # A worker cannot propagate a BaseException to the caller: the
            # executor swallows it and this node's future would stay pending.
            # Settlement normalises SystemExit/KeyboardInterrupt, so a hung
            # future is impossible; the attempt's own layer decides what to
            # report.
            self._settle(e)

    def _forward_result(self, inner_future) -> None:
        """Copy a chained future's result into this node's future."""
        try:
            try:
                self.future.set_result(inner_future.result())
            except concurrent.futures.InvalidStateError:
                pass
        except BaseException as e:
            self._settle(e)

    def _resolve_arguments(self):
        """
        Split ``self.arguments`` back into (args, kwargs), replacing any
        Futures with their results.
        """
        pos = {k: v for k, v in self.arguments.items() if isinstance(k, int)}
        kw = {k: v for k, v in self.arguments.items() if not isinstance(k, int)}

        def materialize(v):
            return _dependency_future(v).result() if is_dependency(v) else v

        args = [materialize(pos[k]) for k in sorted(pos)]
        kwargs = {k: materialize(v) for k, v in kw.items()}
        return args, kwargs


GraphFuture.is_dependency = staticmethod(is_dependency)
