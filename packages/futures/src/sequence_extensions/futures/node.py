"""The graph node: one ``GraphFuture`` per function in the dependency DAG."""

import concurrent.futures
import threading
import time
from collections import deque
from functools import partial

from ._internal.arguments import Arguments
from ._internal.attempt import Attempt, AttemptClaim
from ._internal.lifecycle import Lifecycle
from ._internal.process import ProcessAttempt
from ._internal.settlement import Settlement
from ._internal.thread_attempt import ThreadAttempt
from .policy import AttemptPolicy

__all__ = ["GraphFuture"]


def _function_name(function) -> str:
    """A deterministic display name for a callable, never a memory address."""
    name = getattr(function, "__name__", None)
    if isinstance(name, str) and name:
        return name
    qualname = getattr(function, "__qualname__", None)
    if isinstance(qualname, str) and qualname:
        return qualname
    return type(function).__name__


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

    Attempt options are reserved keyword-only names; a function argument with
    one of these names is not supported.  ``process`` runs each attempt in a child process;
    ``timeout`` bounds one attempt; ``retries`` and ``retry_delay`` retry a
    failed or timed-out attempt; ``on_attempt(attempt, status, error,
    duration)`` reports every attempt.  In process mode the body and its
    arguments must be spawn-picklable, and a returned future is rejected with
    a ``TypeError`` because a future cannot cross the process boundary.
    ``policy=AttemptPolicy(...)`` bundles the attempt options; the flat
    options are sugar for it.
    """

    @staticmethod
    def is_dependency(value) -> bool:
        """Return whether ``value`` is a graph dependency.

        A graph node may depend on another graph node (:class:`GraphFuture`) or
        a plain :class:`concurrent.futures.Future`.  Edge construction and
        argument resolution use this predicate; a pool subclass that inspects a
        node's ``dependencies`` can rely on it to identify them.
        """
        return isinstance(value, (GraphFuture, concurrent.futures.Future))

    @staticmethod
    def dependency_future(dep):
        """The underlying ``concurrent.futures.Future`` of a dependency."""
        return dep.future if isinstance(dep, GraphFuture) else dep

    def __init__(
        self,
        *args,
        process=False,
        policy=None,
        timeout=None,
        retries=0,
        retry_delay=0.0,
        on_attempt=None,
        on_start=None,
        on_end=None,
        on_error=None,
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
        with those names.  The attempt options ``process``, ``policy``,
        ``timeout``, ``retries``, ``retry_delay``, ``on_attempt``, ``on_start``,
        ``on_end``, ``on_error``, and ``guard`` are reserved keyword-only
        names; a node argument with one of those names is not supported.
        ``policy`` is an :class:`AttemptPolicy`; the flat options
        ``timeout``/``retries``/``retry_delay``/``on_attempt`` are sugar for
        constructing one (pass one or the other, not both).
        ``on_start``, ``on_end``, and ``on_error`` fire once per node
        execution (``on_error`` before ``on_end`` on failure).
        """
        if args:
            function = args[0]
            positional = args[1:]
        elif "function" in kwargs:
            function = kwargs.pop("function")
            positional = tuple(kwargs.pop("args", ()))
        else:
            raise TypeError("GraphFuture() missing required argument: 'function'")

        policy = AttemptPolicy.resolve(
            policy,
            timeout=timeout,
            retries=retries,
            retry_delay=retry_delay,
            on_attempt=on_attempt,
        )
        for label, hook in (
            ("on_start", on_start),
            ("on_end", on_end),
            ("on_error", on_error),
            ("guard", guard),
        ):
            if hook is not None and not callable(hook):
                raise TypeError(f"{label} must be callable, got {type(hook).__name__}")

        self.function = function
        self.name = _function_name(function)

        # Keep positional order via integer keys: {0: arg0, 1: arg1, **kwargs}
        self.arguments = Arguments.build_arguments(positional, kwargs)
        self.dependencies = Arguments.dependencies_of(
            self.arguments, GraphFuture.is_dependency
        )
        self._default_arguments = dict(self.arguments)

        self._process = bool(process)
        self._policy = policy
        self._timeout = policy.timeout
        self._retries = policy.retries
        self._retry_delay = policy.retry_delay
        self._on_attempt = policy.on_attempt
        self._on_start = on_start
        self._on_end = on_end
        self._on_error = on_error
        self._guard = guard

        # Argument mutation revision, bumped by override/reset operations.
        self._revision = 0
        self._queued = False
        self._scheduled_revision = None
        # Generation of this evaluation; invalidating bumps it so late
        # callbacks/attempts from the previous run cannot settle the new future.
        self._epoch = 0
        self.future = concurrent.futures.Future()
        # Evaluation signature: revision and dependency epochs used by the
        # current evaluation.  ``None`` until an evaluation is scheduled.
        self._evaluated_revision = None
        self._evaluated_dependencies = None
        # Set once a pool has taken this evaluation into its scheduling walk;
        # lets result() wait for a node whose dependencies are still pending.
        self._evaluation_requested = False
        # The evaluator callback that binds a future returned by this node's
        # body.  Installed transiently by the scheduling pool before dispatch
        # and cleared in ``execute`` finally.
        self._chain_handler = None
        # The graph future returned by this node's body, if any.  Bodies
        # return at most one future; recorded so shape snapshots include
        # runtime edges alongside declared ones.
        self._returned_future = None
        self._returned_epoch = None
        # Pool-side resolved outcome for this epoch (private; a node's raw
        # future stays exactly what the body returned).
        self._resolution = None
        # The pool currently dispatching this node (None for standalone run).
        self._evaluation_pool = None
        # Exactly-once report claim for the in-flight attempt, shared with
        # the process attempt engine.
        self._attempt_claim = AttemptClaim()
        # Guards the check-then-set of ``queued`` and the submit decision so a
        # node is never scheduled twice (and its function never double-runs).
        self._lock = threading.RLock()
        self._cancel_event = threading.Event()
        self._started = False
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

    def graph(self) -> str:
        """Render this node's reachable graph as deterministic ASCII text.

        Equivalent to ``GraphShape.snapshot(self).render()``; inspection only,
        so nothing is executed.
        """
        from .shape import GraphShape

        return GraphShape.snapshot(self).render()

    # ------------------------------------------------------------ #
    # Manipulation (pure state mutation; never touches evaluation state)
    # ------------------------------------------------------------ #
    def override_arguments(self, *args, **kwargs) -> "GraphFuture":
        """
        Replace this node's arguments, recomputing its dependencies.

        Same argument rules as the constructor: positional ``args`` are stored
        under integer keys, ``kwargs`` under their names, and any reserved
        keyword name is rejected with ``TypeError``.  Returns ``self``.
        Only the arguments, dependencies, and revision are mutated; the next
        evaluation reads them lazily.
        """
        Arguments.reject_reserved(kwargs)
        arguments = Arguments.build_arguments(args, kwargs)
        dependencies = Arguments.dependencies_of(arguments, GraphFuture.is_dependency)
        with self._lock:
            self.arguments = arguments
            self.dependencies = dependencies
            self._revision += 1
        return self

    def reset_arguments(self) -> "GraphFuture":
        """
        Restore the arguments this node was built with, recomputing its dependencies.

        Undoes :meth:`override_arguments`: arguments go back to the
        construction-time values wholesale, dependencies are recomputed from
        them, and the revision is bumped.  Returns ``self``.  Only state is
        mutated; the next evaluation reads it lazily.
        """
        with self._lock:
            arguments = dict(self._default_arguments)
            dependencies = Arguments.dependencies_of(arguments, GraphFuture.is_dependency)
            self.arguments = arguments
            self.dependencies = dependencies
            self._revision += 1
        return self

    def override(self, **named) -> "GraphFuture":
        """Merge named argument overrides into the current arguments.

        The call is pure state mutation: ``named`` is merged into the current
        arguments by callable parameter name and ``dependencies`` is
        recomputed; the revision is bumped.  It never inspects or resets
        evaluation state and is allowed while a node is running.  The next
        evaluation reads the new arguments lazily.  Rejects reserved and
        unknown parameter names with ``TypeError`` before any mutation.
        Returns ``self``.
        """
        Arguments.reject_reserved(named)
        with self._lock:
            merged = Arguments.merge_named(self.function, self.arguments, named)
            dependencies = Arguments.dependencies_of(merged, GraphFuture.is_dependency)
            self.arguments = merged
            self.dependencies = dependencies
            self._revision += 1
        return self

    def reset_override(self, name) -> "GraphFuture":
        """Restore one named parameter to its construction-time baseline.

        An explicit input returns to its original value in its original
        positional or keyword slot; a function-default variable loses the
        override keyword so the Python default applies again.  The call is
        pure state mutation: arguments and dependencies are updated and the
        revision is bumped, never touching evaluation state.  Rejects reserved
        and unknown parameter names with ``TypeError`` before any mutation.
        Returns ``self``.
        """
        Arguments.reject_reserved({name: None})
        with self._lock:
            reset = Arguments.reset_named(
                self.function, self.arguments, self._default_arguments, name
            )
            dependencies = Arguments.dependencies_of(reset, GraphFuture.is_dependency)
            self.arguments = reset
            self.dependencies = dependencies
            self._revision += 1
        return self

    def _dependency_signatures(self) -> tuple:
        """Return stable identity/epoch signatures for the declared dependencies."""
        return tuple(
            (id(dep), dep._epoch if isinstance(dep, GraphFuture) else id(dep))
            for dep in self.dependencies
        )

    def _is_current_locked(self) -> bool:
        """True when the settled future matches revision, deps, and returned edge."""
        if not self.future.done():
            return False
        if self._evaluated_revision != self._revision:
            return False
        if self._evaluated_dependencies != self._dependency_signatures():
            return False
        returned = self._returned_future
        if returned is not None and self._returned_epoch != returned._epoch:
            return False
        return True

    def _reset_evaluation_state(self) -> None:
        """Reset one evaluation so a later scheduling pass re-runs it cleanly.

        Caller must hold ``self._lock``.  Preserves ``_revision`` and
        ``_default_arguments``; increments ``_epoch`` and clears evaluation
        signature, lifecycle/attempt/cancel/process/queued/started, returned,
        and transient chain state.
        """
        self._epoch += 1
        self.future = concurrent.futures.Future()
        self._queued = False
        self._scheduled_revision = None
        self._started = False
        self._cancel_event = threading.Event()
        self._attempt_claim = AttemptClaim()
        self._active_process = None
        self._returned_future = None
        self._returned_epoch = None
        self._resolution = None
        self._evaluation_pool = None
        self._evaluated_revision = None
        self._evaluated_dependencies = None
        self._chain_handler = None

    # ------------------------------------------------------------ #
    # Result access
    # ------------------------------------------------------------ #
    def result(self, wait_timeout=None):
        """
        Return this node's result, blocking until it is available.

        A node that has never been evaluated raises a plain ``RuntimeError``
        instead of blocking forever: evaluate it with
        ``pool.result(graph_future)`` or ``run()`` first.  ``wait_timeout``
        (seconds) bounds the wait; on expiry a ``TimeoutError`` is raised.
        Raises ``CancelledError`` if the node was cancelled, and propagates
        the node's function exception if it failed.
        """
        if self._guard is not None and not self.future.done():
            self._guard(self)
        with self._lock:
            known = (
                self.future.done()
                or self._evaluation_requested
                or self._evaluated_revision is not None
                or self._started
                or self._queued
            )
            future = self.future
        if not known:
            raise RuntimeError(
                "GraphFuture has not been evaluated; evaluate it with "
                "pool.result(graph_future) or run()"
            )
        return future.result(timeout=wait_timeout)

    def succeeded(self) -> bool:
        """True only when the node completed successfully (done, not cancelled, no exception)."""
        return (
            self.future.done() and not self.future.cancelled() and self.future.exception() is None
        )

    def run(self):
        """Execute this node inline and return its result.

        Works on any node.  If the current evaluation is current it returns
        the cached result; otherwise stale evaluation state is reset and the
        body runs on the calling thread (spawning a child process in
        ``process`` mode).  The result is read with ``guard`` semantics
        matching ``result()``.
        """
        if self._guard is not None and not self.future.done():
            self._guard(self)
        with self._lock:
            if self._is_current_locked():
                future = self.future
            else:
                if (
                    self.future.done()
                    or self._started
                    or self._queued
                    or self._evaluated_revision is not None
                    or self._returned_future is not None
                ):
                    self._reset_evaluation_state()
                self._evaluation_requested = True
                future = self.future
        self.execute()
        return future.result()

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

        A pending node is cancelled before dispatch and its transient chain
        handler is dropped.  A running node ends cancelled immediately: in
        process mode its child is killed, and in thread mode its cancel flag
        is set, retry waits wake, no further retry runs, and a late attempt
        result is discarded.  Dependents cancel through the normal dependency
        cascade; upstream nodes are untouched.
        """
        state = None
        with self._lock:
            if self.future.done():
                return False
            if not self._started:
                cancelled = self.future.cancel()
                if not cancelled:
                    return False
                self._chain_handler = None
                state = self._resolution
                if state is not None and state.epoch != self._epoch:
                    state = None
                claimed = None
                process_attempt = None
                running = False
            else:
                running = True
                self._cancel_event.set()
                claimed = None if self._process else self._attempt_claim.claim_cancellation()
                process_attempt = self._active_process if self._process else None
        if not running:
            if state is not None:
                from ._internal.resolution import Resolution

                Resolution.cancel_state(state)
            return True
        if claimed is not None:
            attempt, started = claimed
            Attempt.report_attempt(
                self._on_attempt, attempt, "cancelled", None, time.monotonic() - started
            )
        if process_attempt is not None:
            process_attempt.cancel()
        return Settlement.finish_cancelled(self.future)

    def dependency_failed_or_cancelled(self) -> bool:
        """True when a dependency settled with an exception or was cancelled."""
        for dependency in self.dependencies:
            if isinstance(dependency, GraphFuture):
                state = dependency._resolution
                if state is not None and state.epoch == dependency._epoch:
                    resolved = state.resolved
                    if resolved.cancelled():
                        return True
                    if resolved.done() and resolved.exception() is not None:
                        return True
                    if resolved.done():
                        continue
            future = GraphFuture.dependency_future(dependency)
            if future.cancelled():
                return True
            if future.done() and future.exception() is not None:
                return True
        return False

    def cancellation_cause(self):
        """Return the nearest failed dependency exception behind this node, or ``None``.

        Walks dependency edges breadth-first from this node.  A dependency that
        settled with an exception is the cause and its exception object is
        returned; a cancelled dependency is descended through because it was
        itself blocked; a pending or successful dependency is skipped, as are
        non-future values.  Plain ``concurrent.futures.Future`` dependencies are
        leaves with no nested dependencies.  Each future is visited once, so
        the walk is linear in edges, does not recurse, and mutates nothing.
        ``None`` means no dependency failed, so any cancellation came from the
        caller or the pool instead.
        """
        pending = deque(getattr(self, "dependencies", ()) or ())
        seen = set()
        while pending:
            dependency = pending.popleft()
            if isinstance(dependency, GraphFuture):
                dependency_future = dependency.future
                nested = list(dependency.dependencies)
                if dependency._returned_future is not None:
                    nested.append(dependency._returned_future)
                state = dependency._resolution
                if state is not None and state.epoch == dependency._epoch:
                    resolved = state.resolved
                    marker = id(resolved)
                    if marker not in seen and resolved.done():
                        seen.add(marker)
                        if resolved.cancelled():
                            pending.extend(nested)
                            continue
                        exc = resolved.exception()
                        if exc is not None:
                            return exc
            elif isinstance(dependency, concurrent.futures.Future):
                dependency_future = dependency
                nested = ()
            else:
                continue
            marker = id(dependency_future)
            if marker in seen:
                continue
            seen.add(marker)
            if dependency_future.cancelled():
                pending.extend(nested)
                continue
            if not dependency_future.done():
                continue
            exc = dependency_future.exception()
            if exc is not None:
                return exc
            if isinstance(dependency, GraphFuture):
                value = dependency_future.result()
                if isinstance(value, concurrent.futures.Future):
                    pending.append(value)
        return None

    def set_chain_handler(self, handler) -> None:
        """Install the transient callback for a body-returned ``GraphFuture``."""
        with self._lock:
            self._chain_handler = handler

    # ------------------------------------------------------------ #
    # Execution (runs on a pool worker thread)
    # ------------------------------------------------------------ #
    def settle_exception(self, exc, *, epoch=None) -> None:
        """Settle this node's future unless it is already done.

        With ``epoch`` supplied, a stale completion from a previous evaluation
        is ignored instead of settling the new future.
        """
        if epoch is None:
            Settlement.settle_exception(self.future, exc)
            return
        with self._lock:
            if epoch != self._epoch:
                return
            future = self.future
        Settlement.settle_exception(future, exc)

    def settle_result(self, value, *, epoch=None) -> bool:
        """Settle this node's future with ``value`` unless it is already done.

        Returns ``True`` when the result was set now and ``False`` when a done
        or cancelled future, or a stale ``epoch``, kept its existing outcome.
        The value is not normalised.  With ``epoch`` supplied, a stale
        completion from a previous evaluation is ignored.
        """
        if epoch is None:
            return Settlement.settle_result(self.future, value)
        with self._lock:
            if epoch != self._epoch:
                return False
            future = self.future
        return Settlement.settle_result(future, value)

    def execute(self, epoch=None) -> None:
        """Execute this node inline and settle ``future`` once.

        Public execution seam for workers and pool subclasses: it runs the
        current evaluation on the calling thread (spawning a child in process
        mode), fires the lifecycle hooks, and settles ``future`` at most once.
        When ``epoch`` is supplied, a completion from an evaluation older than
        ``self._epoch`` is ignored; a node already started or settled is left
        alone.  Guard and caching stay in :meth:`run`.
        """
        with self._lock:
            if epoch is None:
                epoch = self._epoch
            elif epoch != self._epoch:
                return
            if self.future.done() or self._started:
                # The pool may have cancelled this node after it was queued
                # but before the worker picked it up; do not run side effects.
                if epoch == self._epoch:
                    self._evaluation_pool = None
                return
            self._started = True
            self._evaluated_revision = self._revision
            self._evaluated_dependencies = self._dependency_signatures()
            arguments = dict(self.arguments)
            self.future.add_done_callback(partial(Lifecycle.end, self))
            resolution = self._resolution
            if resolution is not None and resolution.epoch != epoch:
                resolution = None
        if resolution is not None:
            from ._internal.resolution import Resolution

            Resolution.start_state(resolution)
        try:
            Lifecycle.start(self)
            try:
                args, kwargs = self.resolve_arguments(arguments)
            except BaseException as e:
                # A worker cannot propagate a BaseException to the caller: the
                # executor swallows it and this node's future would stay pending.
                # Settlement normalises SystemExit/KeyboardInterrupt, so a hung
                # future is impossible; the attempt's own layer decides what to
                # report.
                self.settle_exception(e, epoch=epoch)
                return
            if self._process:
                ProcessAttempt.start(self, args, kwargs, epoch=epoch)
            else:
                ThreadAttempt(self, args, kwargs, epoch=epoch).run()
        finally:
            with self._lock:
                if epoch == self._epoch:
                    self._chain_handler = None
                    self._evaluation_pool = None

    def resolve_arguments(self, arguments=None):
        """
        Split arguments back into (args, kwargs), replacing any
        Futures with their results.

        Inside a pool evaluation, dependency values are their pool-resolved
        outcomes (including recursively returned work).  A standalone run uses
        the dependency's raw result unchanged.
        """
        from ._internal.resolution import Resolution

        if arguments is None:
            arguments = self.arguments
        pos = {k: v for k, v in arguments.items() if isinstance(k, int)}
        kw = {k: v for k, v in arguments.items() if not isinstance(k, int)}
        pool = self._evaluation_pool

        def materialize(v):
            if isinstance(v, GraphFuture):
                if pool is not None:
                    return Resolution.materialize_node_dependency(v)
                return v.future.result()
            if isinstance(v, concurrent.futures.Future):
                if pool is not None:
                    return Resolution.materialize_plain_dependency(pool, v)
                return v.result()
            return v

        args = [materialize(pos[k]) for k in sorted(pos)]
        kwargs = {k: materialize(v) for k, v in kw.items()}
        return args, kwargs
