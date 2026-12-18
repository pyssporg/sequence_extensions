"""The future surface: one step and its own state."""

import concurrent.futures

from ._internal.arguments import Arguments
from ._internal.core import FutureBase
from ._internal.engine import Execution, run_attempts
from ._internal.errors import UnavailableInputError
from ._internal.outcome import normalise_exception
from ._internal.policy import AttemptPolicy
from ._internal.state import StepState

__all__ = ["AttemptPolicy", "RecursiveFuture", "UnavailableInputError"]


def _function_name(function) -> str:
    name = getattr(function, "__name__", None)
    if isinstance(name, str) and name:
        return name
    qualname = getattr(function, "__qualname__", None)
    if isinstance(qualname, str) and qualname:
        return qualname
    return type(function).__name__


def _safe_hook(callback, *args) -> None:
    if callback is None:
        return
    try:
        callback(*args)
    except BaseException:
        pass


class RecursiveFuture(FutureBase):
    """One step in a recursive dependency graph.

    The step owns its callable, inputs, attempt policy, lifecycle hooks, and
    its latest raw outcome.  It does not schedule a graph or resolve returned
    work; that belongs to :class:`RecursivePool`.
    """

    @staticmethod
    def is_dependency(value) -> bool:
        """Whether ``value`` is a step or plain Future dependency."""
        return isinstance(value, (FutureBase, concurrent.futures.Future))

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
        if args:
            function = args[0]
            positional = args[1:]
        elif "function" in kwargs:
            function = kwargs.pop("function")
            positional = tuple(kwargs.pop("args", ()))
        else:
            raise TypeError("RecursiveFuture() missing required argument: 'function'")
        if not callable(function):
            raise TypeError(f"function must be callable, got {type(function).__name__}")

        resolved_policy = AttemptPolicy.resolve(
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
        self._process = bool(process)
        self._policy = resolved_policy
        self._on_start = on_start
        self._on_end = on_end
        self._on_error = on_error
        self._guard = guard

        state = StepState()
        state.arguments = Arguments.build_arguments(positional, kwargs)
        state.dependencies = Arguments.dependencies_of(state.arguments, self.is_dependency)
        state.default_arguments = dict(state.arguments)
        self._state = state

    # ------------------------------------------------------------ #
    # Read-only introspection
    # ------------------------------------------------------------ #
    @property
    def revision(self) -> int:
        with self._state.lock:
            return self._state.revision

    @property
    def generation(self) -> int:
        with self._state.lock:
            return self._state.generation

    @property
    def arguments(self) -> dict:
        with self._state.lock:
            return dict(self._state.arguments)

    @property
    def dependencies(self) -> list:
        with self._state.lock:
            return list(self._state.dependencies)

    @property
    def declared_dependencies(self) -> tuple:
        """Declared dependencies that are graph steps (plain futures omitted)."""
        with self._state.lock:
            return tuple(dep for dep in self._state.dependencies if isinstance(dep, FutureBase))

    @property
    def returned_dependency(self):
        with self._state.lock:
            return self._state.returned_dependency

    @property
    def failure_origin(self):
        """The failed step behind the current cancellation, when one exists."""
        with self._state.lock:
            outcome = self._state.outcome
            if outcome is None or not outcome.cancelled():
                return None
            return self._state.failure_origin

    def __str__(self):
        return f"[RecursiveFuture] {self.name} done={self.done()}"

    def __repr__(self):
        return f"[RecursiveFuture] {self.name} {self.arguments} done={self.done()}"

    def set_name(self, name) -> "RecursiveFuture":
        self.name = name
        return self

    # ------------------------------------------------------------ #
    # Input mutation (invalidates stored outcome and origin)
    # ------------------------------------------------------------ #
    def override_arguments(self, *args, **kwargs) -> "RecursiveFuture":
        Arguments.reject_reserved(kwargs)
        arguments = Arguments.build_arguments(args, kwargs)
        dependencies = Arguments.dependencies_of(arguments, self.is_dependency)
        with self._state.lock:
            self._state.arguments = arguments
            self._state.dependencies = dependencies
            self._state.revision += 1
            self._state.invalidate_locked()
        return self

    def reset_arguments(self) -> "RecursiveFuture":
        with self._state.lock:
            arguments = dict(self._state.default_arguments)
            dependencies = Arguments.dependencies_of(arguments, self.is_dependency)
            self._state.arguments = arguments
            self._state.dependencies = dependencies
            self._state.revision += 1
            self._state.invalidate_locked()
        return self

    def override(self, **named) -> "RecursiveFuture":
        Arguments.reject_reserved(named)
        with self._state.lock:
            merged = Arguments.merge_named(self.function, self._state.arguments, named)
            dependencies = Arguments.dependencies_of(merged, self.is_dependency)
            self._state.arguments = merged
            self._state.dependencies = dependencies
            self._state.revision += 1
            self._state.invalidate_locked()
        return self

    def reset_input(self, name) -> "RecursiveFuture":
        Arguments.reject_reserved({name: None})
        with self._state.lock:
            reset = Arguments.reset_named(
                self.function, self._state.arguments, self._state.default_arguments, name
            )
            dependencies = Arguments.dependencies_of(reset, self.is_dependency)
            self._state.arguments = reset
            self._state.dependencies = dependencies
            self._state.revision += 1
            self._state.invalidate_locked()
        return self

    def clear_state(self) -> "RecursiveFuture":
        """Clear the stored run outcome and origin; stale settlements are ignored."""
        with self._state.lock:
            self._state.invalidate_locked()
        return self

    # ------------------------------------------------------------ #
    # Outcome state helpers (delegated to the shared StepState)
    # ------------------------------------------------------------ #
    def _outcome_is_current(self) -> bool:
        return self._state.outcome_is_current()

    def _fresh_outcome(self):
        return self._state.fresh_outcome()

    def _start_execution(self):
        with self._state.lock:
            generation, outcome = self._state.begin_outcome_locked()
            execution = Execution(self)
            self._state.execution = execution
            self._state.execution_generation = generation
            return execution, generation, outcome

    def _begin_outcome(self):
        with self._state.lock:
            return self._state.begin_outcome_locked()

    def _settle_result(self, outcome, generation, value) -> bool:
        return self._state.settle_result(outcome, generation, value)

    def _settle_failure(self, outcome, generation, error):
        return self._state.settle_failure(outcome, generation, error)

    def _settle_cancelled(self, outcome, generation, origin) -> bool:
        return self._state.settle_cancelled(outcome, generation, origin)

    def _commit_cancelled(self, outcome, generation, origin):
        return self._state.commit_cancelled(outcome, generation, origin)

    def _commit_failure(self, outcome, generation, error):
        return self._state.commit_failure(outcome, generation, error)

    # ------------------------------------------------------------ #
    # Lifecycle hooks
    # ------------------------------------------------------------ #
    def _fire_start(self) -> None:
        _safe_hook(self._on_start, self)

    def _fire_end(self, error=None) -> None:
        if error is not None:
            _safe_hook(self._on_error, self, error)
        _safe_hook(self._on_end, self)

    def _fire_cancel_lifecycle(self) -> None:
        with self._state.lock:
            execution = self._state.execution
        if execution is not None:
            execution.finish_lifecycle(None)

    # ------------------------------------------------------------ #
    # Result access and cancellation
    # ------------------------------------------------------------ #
    def result(self, timeout=None):
        with self._state.lock:
            outcome = self._state.outcome
        if self._guard is not None and (outcome is None or not outcome.done()):
            self._guard(self)
        if outcome is None:
            raise RuntimeError(
                "RecursiveFuture has no current outcome; run it or evaluate its graph"
            )
        return outcome.result(timeout=timeout)

    def exception(self, timeout=None):
        with self._state.lock:
            outcome = self._state.outcome
        if self._guard is not None and (outcome is None or not outcome.done()):
            self._guard(self)
        if outcome is None:
            raise RuntimeError(
                "RecursiveFuture has no current outcome; run it or evaluate its graph"
            )
        return outcome.exception(timeout=timeout)

    def done(self) -> bool:
        with self._state.lock:
            outcome = self._state.outcome
        return outcome is not None and outcome.done()

    def cancelled(self) -> bool:
        with self._state.lock:
            outcome = self._state.outcome
        return outcome is not None and outcome.cancelled()

    def succeeded(self) -> bool:
        with self._state.lock:
            outcome = self._state.outcome
        if outcome is None or not outcome.done() or outcome.cancelled():
            return False
        return outcome.exception() is None

    def add_done_callback(self, fn) -> None:
        with self._state.lock:
            outcome = self._state.outcome
        if outcome is None:
            raise RuntimeError("RecursiveFuture has no current outcome")
        outcome.add_done_callback(lambda _outcome: fn(self))

    def cancel(self) -> bool:
        cancelled = self._state.cancel_current(None)
        if cancelled is None:
            return False
        was_running, execution = cancelled
        if execution is not None:
            if was_running:
                execution.cancel()
            else:
                execution.finish_lifecycle(None)
        return True

    # ------------------------------------------------------------ #
    # Direct execution
    # ------------------------------------------------------------ #
    @staticmethod
    def _settled_value(value, key):
        if isinstance(value, (FutureBase, concurrent.futures.Future)):
            if not value.done() or value.cancelled():
                raise UnavailableInputError(f"input {key!r} is not a settled value")
            try:
                resolved = value.result()
            except BaseException as exc:
                raise UnavailableInputError(
                    f"input {key!r} is not a settled value"
                ) from exc
            if isinstance(resolved, (FutureBase, concurrent.futures.Future)):
                raise UnavailableInputError(f"input {key!r} is not a settled value")
            return resolved
        return value

    def _resolve_direct_arguments(self):
        with self._state.lock:
            arguments = dict(self._state.arguments)
        pos = {key: value for key, value in arguments.items() if isinstance(key, int)}
        kw = {key: value for key, value in arguments.items() if not isinstance(key, int)}
        args = [self._settled_value(pos[key], key) for key in sorted(pos)]
        kwargs = {key: self._settled_value(value, key) for key, value in kw.items()}
        return args, kwargs

    def run(self):
        """Execute this step directly and freshly; return its exact raw result."""
        execution, generation, outcome = self._start_execution()
        execution.fire_start()
        try:
            args, kwargs = self._resolve_direct_arguments()
        except BaseException as exc:
            exc = normalise_exception(exc)
            self._settle_failure(outcome, generation, exc)
            execution.finish_lifecycle(exc)
            return outcome.result()
        run_attempts(self, execution, outcome, generation, args, kwargs)
        return outcome.result()

    # ------------------------------------------------------------ #
    # Internal pool helpers
    # ------------------------------------------------------------ #
    def _snapshot_arguments(self) -> dict:
        with self._state.lock:
            return dict(self._state.arguments)

    def _resolve_pool_arguments(self, arguments, resolve_dependency):
        pos = {key: value for key, value in arguments.items() if isinstance(key, int)}
        kw = {key: value for key, value in arguments.items() if not isinstance(key, int)}

        def materialize(value):
            if isinstance(value, (FutureBase, concurrent.futures.Future)):
                return resolve_dependency(value)
            return value

        args = [materialize(pos[key]) for key in sorted(pos)]
        kwargs = {key: materialize(value) for key, value in kw.items()}
        return args, kwargs
