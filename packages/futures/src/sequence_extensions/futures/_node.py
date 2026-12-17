"""The graph node: one ``GraphFuture`` per function in the dependency DAG."""

import concurrent.futures
import threading
import time
from functools import partial

from ._errors import AlreadyBoundError, UnboundNodeError
from ._settlement import _finish_cancelled, settle_exception
from .mechanics import run_with_timeout
from .process_future import (
    ProcessFuture,
    _non_negative,
    _positive_or_none,
    _validate_retries,
)


def _process_node_body(fn, *args, **kwargs):
    """Process-mode wrapper: reject a future return with a clear ``TypeError``."""
    result = fn(*args, **kwargs)
    if isinstance(result, (GraphFuture, concurrent.futures.Future)):
        raise TypeError(
            "a node body run in process mode must return a picklable value, not a future"
        )
    return result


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

    Attempt options are reserved keyword-only names, the same precedent as
    :class:`ProcessFuture`: a function argument with one of these names is
    not supported.  ``process`` runs each attempt in a child process;
    ``timeout`` bounds one attempt; ``retries`` and ``retry_delay`` retry a
    failed or timed-out attempt; ``on_attempt(attempt, status, error,
    duration)`` reports every attempt.  In process mode the body and its
    arguments must be spawn-picklable, and a returned future is rejected with
    a ``TypeError`` because a future cannot cross the process boundary.
    """

    # The declared function and edges are mutable until a pool claims the node,
    # then frozen: changing them after wiring would silently corrupt scheduling.
    _FROZEN_AFTER_BIND = frozenset({"function", "arguments", "dependencies"})

    def __setattr__(self, name, value):
        if name in self._FROZEN_AFTER_BIND and getattr(self, "_bound_pool", None) is not None:
            raise AttributeError(f"{name} is read-only after the node is bound to a pool")
        super().__setattr__(name, value)

    def __init__(
        self,
        *args,
        process=False,
        timeout=None,
        retries=0,
        retry_delay=0.0,
        on_attempt=None,
        guard=None,
        **kwargs,
    ):
        """Create a node; Future values among the arguments become dependencies.

        Both :class:`GraphFuture` and plain :class:`concurrent.futures.Future`
        values are awaited before the function runs, so a node can depend on a
        future produced outside the graph layer.

        The function is normally the first positional argument.  The
        ``GraphFuture(function=fn, args=(...))`` keyword form is also
        accepted.  When a positional function is present, ``function`` and
        ``args`` in ``kwargs`` are ordinary arguments for the node instead
        of constructor keywords — a node may legitimately accept parameters
        with those names.  The attempt options ``process``, ``timeout``,
        ``retries``, ``retry_delay``, and ``on_attempt`` are reserved
        keyword-only names; a node argument with one of those names is not
        supported.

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

        if on_attempt is not None and not callable(on_attempt):
            raise TypeError(f"on_attempt must be callable, got {type(on_attempt).__name__}")
        if guard is not None and not callable(guard):
            raise TypeError(f"guard must be callable, got {type(guard).__name__}")

        self.function = function
        self.name = getattr(function, "__name__", str(function))

        # Keep positional order via integer keys: {0: arg0, 1: arg1, **kwargs}
        self.arguments = {**{i: arg for i, arg in enumerate(positional)}, **kwargs}
        self.dependencies = [x for x in self.arguments.values() if is_dependency(x)]

        self._process = bool(process)
        self._timeout = _positive_or_none(timeout, "timeout")
        self._retries = _validate_retries(retries)
        self._retry_delay = _non_negative(retry_delay, "retry_delay")
        self._on_attempt = on_attempt
        self._guard = guard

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
        self._cancel_event = threading.Event()
        self._started = False
        self._current_attempt = None
        self._attempt_started = None
        self._attempt_reported = False
        self._active_process = None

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
        instead of blocking forever: evaluate it with ``pool.result(graph_future)``
        or ``pool.bind(graph_future)`` first.  ``wait_timeout`` (seconds) bounds the wait; on
        expiry a ``TimeoutError`` is raised.  Raises ``CancelledError`` if the
        node was cancelled (directly or because a dependency failed), and
        propagates the node's function exception if it failed.
        """
        if self._guard is not None and not self.future.done():
            self._guard(self)
        if self._bound_pool is None and not self.future.done():
            raise UnboundNodeError(
                "GraphFuture is not bound to a GraphPool; evaluate it with "
                "pool.result(graph_future) or pool.bind(graph_future)"
            )
        return self.future.result(timeout=wait_timeout)

    def succeeded(self) -> bool:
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

    def cancel(self) -> bool:
        """Cancel this node; idempotent, and ``False`` once it is done.

        A pending node is cancelled before dispatch.  A running node ends
        cancelled immediately: in process mode its child is killed, and in
        thread mode its cancel flag is set, retry waits wake, no further
        retry runs, and a late attempt result is discarded.  Dependents cancel
        through the normal dependency cascade; upstream nodes are untouched.
        """
        with self._lock:
            if self.future.done():
                return False
            if not self._started:
                return self.future.cancel()
            self._cancel_event.set()
            report = None
            if (
                not self._process
                and self._current_attempt is not None
                and not self._attempt_reported
            ):
                self._attempt_reported = True
                report = (
                    self._current_attempt,
                    "cancelled",
                    None,
                    time.monotonic() - self._attempt_started,
                )
            process_future = self._active_process if self._process else None
        if report is not None:
            self._report_attempt(*report)
        if process_future is not None:
            process_future.cancel()
        return _finish_cancelled(self.future)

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
                        lambda _f, node=self, p=pool, d=dispatch: node._on_dep_done(p, dispatch=d)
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
            if self.future.cancelled():
                return
            if self._dependency_failed_or_cancelled():
                self.future.cancel()
                return
            self._pool = pool
        pool._schedule_node(self)

    # ------------------------------------------------------------ #
    # Execution (runs on a pool worker thread)
    # ------------------------------------------------------------ #
    def _settle_exception(self, exc) -> None:
        """Settle this node's future unless it is already done."""
        settle_exception(self.future, exc)

    def _report_attempt(self, attempt, status, error, duration) -> None:
        """Invoke the optional attempt callback; its exception is swallowed."""
        callback = self._on_attempt
        if callback is None:
            return
        try:
            callback(attempt, status, error, duration)
        except BaseException:
            pass

    def _timeout_error(self, attempt) -> TimeoutError:
        return TimeoutError(f"attempt {attempt} exceeded {self._timeout} s")

    def _complete_result(self, result) -> None:
        """Chain a returned future or set a plain result on this node."""
        try:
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
            self._settle_exception(e)

    def _run(self) -> None:
        """Execute this node on a worker thread and settle ``future``."""
        with self._lock:
            if self.future.done():
                # The pool may have cancelled this node after it was queued
                # but before the worker picked it up; do not run side effects.
                return
            self._started = True
        try:
            args, kwargs = self._resolve_arguments()
        except BaseException as e:
            # A worker cannot propagate a BaseException to the caller: the
            # executor swallows it and this node's future would stay pending.
            # Settlement normalises SystemExit/KeyboardInterrupt, so a hung
            # future is impossible; the attempt's own layer decides what to
            # report.
            self._settle_exception(e)
            return
        if self._process:
            self._run_process(args, kwargs)
        else:
            self._run_thread(args, kwargs)

    def _run_thread(self, args, kwargs) -> None:
        """Run in-thread attempts with optional timeout, retries, and reporting."""
        attempts = self._retries + 1
        for attempt in range(1, attempts + 1):
            with self._lock:
                if self._cancel_event.is_set() or self.future.done():
                    return
                started = time.monotonic()
                self._current_attempt = attempt
                self._attempt_started = started
                self._attempt_reported = False

            if self._timeout is not None:
                outcome = run_with_timeout(
                    lambda: self.function(*args, **kwargs),
                    self._timeout,
                    thread_name="graph-attempt",
                )
                if outcome.timed_out:
                    status, error, value = "timeout", self._timeout_error(attempt), None
                elif outcome.error is not None:
                    status, error, value = "error", outcome.error, None
                else:
                    status, error, value = "ok", None, outcome.value
            else:
                try:
                    value = self.function(*args, **kwargs)
                except BaseException as exc:
                    status, error, value = "error", exc, None
                else:
                    status, error = "ok", None

            duration = time.monotonic() - started
            with self._lock:
                cancelled = self._cancel_event.is_set() or self.future.done()
                should_report = not self._attempt_reported
                if should_report:
                    self._attempt_reported = True
                report = None
                if should_report:
                    if cancelled:
                        report = (attempt, "cancelled", None, duration)
                    else:
                        report = (attempt, status, error, duration)
                self._current_attempt = None
                self._attempt_started = None
            if report is not None:
                self._report_attempt(*report)
            if cancelled or self._cancel_event.is_set() or self.future.done():
                return
            if status == "ok":
                self._complete_result(value)
                return
            if attempt == attempts:
                self._settle_exception(error)
                return
            if self._retry_delay and self._cancel_event.wait(self._retry_delay):
                return
            if self._cancel_event.is_set() or self.future.done():
                return

    def _run_process(self, args, kwargs) -> None:
        """Run attempts in a child process through ``ProcessFuture``."""
        if self._cancel_event.is_set() or self.future.done():
            return
        process_future = ProcessFuture(
            partial(_process_node_body, self.function, *args, **kwargs),
            timeout=self._timeout,
            retries=self._retries,
            retry_delay=self._retry_delay,
            on_attempt=self._on_attempt,
        )
        with self._lock:
            if self._cancel_event.is_set() or self.future.done():
                cancel_early = True
            else:
                self._active_process = process_future
                cancel_early = False
        if cancel_early:
            process_future.cancel()
            return
        process_future.add_done_callback(self._forward_process)

    def _forward_process(self, process_future) -> None:
        """Copy a process future's outcome into this node's future."""
        with self._lock:
            if self._active_process is process_future:
                self._active_process = None
        if process_future.cancelled():
            _finish_cancelled(self.future)
            return
        try:
            value = process_future.result()
        except BaseException as e:
            self._settle_exception(e)
        else:
            try:
                self.future.set_result(value)
            except concurrent.futures.InvalidStateError:
                pass

    def _forward_result(self, inner_future) -> None:
        """Copy a chained future's result into this node's future."""
        try:
            try:
                self.future.set_result(inner_future.result())
            except concurrent.futures.InvalidStateError:
                pass
        except BaseException as e:
            self._settle_exception(e)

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
