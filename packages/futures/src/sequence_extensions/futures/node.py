"""The graph node: one ``GraphFuture`` per function in the dependency DAG."""

import concurrent.futures
import threading
import time
from functools import partial

from ._internal.arguments import Arguments
from ._internal.attempt import Attempt, AttemptClaim
from ._internal.errors import AlreadyBoundError, UnboundNodeError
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

    # The declared function and edges are mutable until a pool claims the node,
    # then frozen: changing them after wiring would silently corrupt scheduling.
    FROZEN_AFTER_BIND = frozenset({"function", "arguments", "dependencies"})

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

    def __setattr__(self, name, value):
        if name in self.FROZEN_AFTER_BIND and getattr(self, "_bound_pool", None) is not None:
            raise AttributeError(f"{name} is read-only after the node is bound to a pool")
        super().__setattr__(name, value)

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

        self._queued = False
        # Generation of this evaluation; invalidating bumps it so late
        # callbacks/attempts from the previous run cannot settle the new future.
        self._epoch = 0
        self.future = concurrent.futures.Future()
        # The pool that claimed this node.  Ownership is the only pool state
        # the node keeps; scheduling and dependency callbacks live in the pool.
        self._bound_pool = None
        # The evaluator callback that binds a future returned by this node's
        # body.  Installed by the owning pool; the node never calls the pool
        # directly.
        self._chain_handler = None
        # The graph future returned by this node's body, if any.  Bodies
        # return at most one future; recorded so shape snapshots include
        # runtime edges even after the chain is forwarded.
        self._returned_future = None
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
        so nothing is executed or bound.
        """
        from .shape import GraphShape

        return GraphShape.snapshot(self).render()

    # ------------------------------------------------------------ #
    # Manipulation (valid before a pool claims the node)
    # ------------------------------------------------------------ #
    def override_arguments(self, *args, **kwargs) -> "GraphFuture":
        """
        Replace this node's arguments, recomputing its dependencies.

        Same argument rules as the constructor: positional ``args`` are stored
        under integer keys, ``kwargs`` under their names, and any reserved
        keyword name is rejected with ``TypeError``.  Returns ``self``.
        Raises ``AlreadyBoundError`` once a pool claimed the node.
        """
        Arguments.reject_reserved(kwargs)
        with self._lock:
            if self._bound_pool is not None:
                raise AlreadyBoundError(
                    "arguments are read-only after the node is bound to a pool; "
                    "override arguments before binding"
                )
            self.arguments = Arguments.build_arguments(args, kwargs)
            self.dependencies = Arguments.dependencies_of(
                self.arguments, GraphFuture.is_dependency
            )
        return self

    def reset_arguments(self) -> "GraphFuture":
        """
        Restore the arguments this node was built with, recomputing its dependencies.

        Undoes :meth:`override_arguments`: arguments go back to the
        construction-time values wholesale, dependencies are recomputed from
        them, and the node is usable before a pool claims it.  Returns
        ``self``.  Raises ``AlreadyBoundError`` once a pool claimed the node.
        """
        with self._lock:
            if self._bound_pool is not None:
                raise AlreadyBoundError(
                    "arguments are read-only after the node is bound to a pool; "
                    "reset arguments before binding"
                )
            self.arguments = dict(self._default_arguments)
            self.dependencies = Arguments.dependencies_of(
                self.arguments, GraphFuture.is_dependency
            )
        return self

    def override(self, **named) -> "GraphFuture":
        """Merge named argument overrides and, if bound, invalidate downstream.

        Before a pool binds the node, ``named`` is merged into the current
        arguments by callable parameter name and ``dependencies`` is
        recomputed; unlike :meth:`override_arguments` this is a merge, not a
        wholesale replacement.  After the node is bound to a pool, the merge is
        applied to that node and the node plus every transitive dependent in
        the same pool (following declared and returned edges) is reset so the
        next ``pool.result(...)`` re-runs only that invalidated path.  Upstream
        settled nodes are untouched.  Rejects with ``RuntimeError`` if the node
        or any invalidated dependent is in-flight (started and not settled).
        Returns ``self``.
        """
        Arguments.reject_reserved(named)
        with self._lock:
            if self._bound_pool is None:
                merged = Arguments.merge_named(self.function, self.arguments, named)
                self.arguments = merged
                self.dependencies = Arguments.dependencies_of(
                    merged, GraphFuture.is_dependency
                )
                return self
            pool = self._bound_pool
        from ._internal.binding import PoolBinding

        PoolBinding.override_node(pool, self, named)
        return self

    def _reset_evaluation_state(self) -> None:
        """Reset one invalidated node so a later bind re-runs it cleanly.

        Caller must hold ``self._lock``.  Preserves ``_bound_pool`` and
        ``_default_arguments``; clears lifecycle, attempt, cancel, process,
        returned-chain, and epoch state.
        """
        self._epoch += 1
        self.future = concurrent.futures.Future()
        self._queued = False
        self._started = False
        self._cancel_event = threading.Event()
        self._attempt_claim = AttemptClaim()
        self._active_process = None
        self._returned_future = None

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

    def run(self):
        """Execute this node inline and return its result.

        No pool is involved and the node is left unbound; ``run()`` is for a
        standalone node created for direct execution.  The body runs on the
        calling thread (spawning a child process in ``process`` mode), and
        the result is read with ``guard`` semantics matching ``result()``.
        Calling ``run()`` on a node that is bound to a ``GraphPool`` raises
        ``AlreadyBoundError`` — evaluate it through the pool instead.
        """
        if self._bound_pool is not None:
            raise AlreadyBoundError(
                "run() is for unbound nodes; evaluate a bound node with pool.result()"
            )
        if self._guard is not None and not self.future.done():
            self._guard(self)
        self._run()
        return self.future.result()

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
            claimed = None if self._process else self._attempt_claim.claim_cancellation()
            process_attempt = self._active_process if self._process else None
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
            future = GraphFuture.dependency_future(dependency)
            if future.cancelled():
                return True
            if future.done() and future.exception() is not None:
                return True
        return False

    def set_chain_handler(self, handler) -> None:
        """Install the evaluator callback for a body-returned ``GraphFuture``."""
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

    def _run(self, epoch=None) -> None:
        """Execute this node on a worker thread and settle ``future``."""
        with self._lock:
            if epoch is None:
                epoch = self._epoch
            elif epoch != self._epoch:
                return
            if self.future.done():
                # The pool may have cancelled this node after it was queued
                # but before the worker picked it up; do not run side effects.
                return
            self._started = True
            self.future.add_done_callback(partial(Lifecycle.end, self))
        Lifecycle.start(self)
        try:
            args, kwargs = self.resolve_arguments()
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

    def resolve_arguments(self):
        """
        Split ``self.arguments`` back into (args, kwargs), replacing any
        Futures with their results.
        """
        pos = {k: v for k, v in self.arguments.items() if isinstance(k, int)}
        kw = {k: v for k, v in self.arguments.items() if not isinstance(k, int)}

        def materialize(v):
            return (
                GraphFuture.dependency_future(v).result()
                if GraphFuture.is_dependency(v)
                else v
            )

        args = [materialize(pos[k]) for k in sorted(pos)]
        kwargs = {k: materialize(v) for k, v in kw.items()}
        return args, kwargs
