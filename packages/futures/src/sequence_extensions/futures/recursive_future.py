"""The future surface: one step and its own state."""

import concurrent.futures

from ._internal import invalidation
from ._internal.arguments import Arguments
from ._internal.core import FailureOrigin, FutureBase, function_name
from ._internal.engine import run_attempts
from ._internal.errors import UnavailableInputError
from ._internal.outcome import normalise_exception
from ._internal.policy import AttemptPolicy
from ._internal.state import StepState
from ._internal.step import StepInterface

__all__ = ["AttemptPolicy", "RecursiveFuture", "UnavailableInputError", "unpack"]

_UNSET = object()


def _collect_values(*values):
    return list(values)


_collect_values.__name__ = "collect"


def unpack(futures):
    """Return one step collecting an iterable of futures into a list of results."""
    if isinstance(futures, (str, bytes)) or not hasattr(futures, "__iter__"):
        raise TypeError("unpack() expects an iterable of futures")
    return RecursiveFuture(_collect_values, *futures)


def _declared_states(dependencies):
    states = []
    for dep in dependencies:
        if isinstance(dep, FutureBase):
            state = invalidation.state_of(dep)
            if state is not None:
                states.append(state)
    return states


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
        on_resolved=None,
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
            ("on_resolved", on_resolved),
            ("guard", guard),
        ):
            if hook is not None and not callable(hook):
                raise TypeError(f"{label} must be callable, got {type(hook).__name__}")

        self.function = function
        self.name = function_name(function)
        self._guard = guard

        state = StepState()
        state.arguments = Arguments.build_arguments(positional, kwargs)
        state.dependencies = Arguments.dependencies_of(state.arguments, self.is_dependency)
        state.default_arguments = dict(state.arguments)
        self._state = state
        self._step = StepInterface(
            self,
            state,
            policy=resolved_policy,
            process=bool(process),
            on_start=on_start,
            on_end=on_end,
            on_error=on_error,
            on_resolved=on_resolved,
        )
        invalidation.replace_declared(state, _declared_states(state.dependencies))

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
    def policy(self) -> AttemptPolicy:
        with self._state.lock:
            return self._state.policy

    @staticmethod
    def describe_parameters(function) -> tuple:
        """Return descriptor mappings for a callable's parameters."""
        return Arguments.describe_parameters(function)

    @staticmethod
    def describe_call(function, *args, **kwargs) -> tuple:
        """Return parameter descriptors with values supplied by a call."""
        return RecursiveFuture._parameter_records(
            function, Arguments.build_arguments(args, kwargs)
        )

    @staticmethod
    def _parameter_records(function, arguments) -> tuple:
        bound = Arguments.bound_parameters(function, arguments)
        out = []
        for descriptor in Arguments.describe_parameters(function):
            item = dict(descriptor)
            name = item["name"]
            supplied = name in bound
            if supplied:
                value = bound[name]
            elif item["has_default"]:
                value = item["default"]
            else:
                value = None
            item["supplied"] = supplied
            item["value"] = value
            item["dependency"] = supplied and RecursiveFuture.is_dependency(value)
            out.append(item)
        return tuple(out)

    @property
    def parameters(self) -> tuple:
        """Return this step's parameter descriptors with current bound values."""
        with self._state.lock:
            arguments = dict(self._state.arguments)
        return RecursiveFuture._parameter_records(self.function, arguments)

    @property
    def failure_origin(self):
        """The failed step and error behind the current non-success outcome."""
        with self._state.lock:
            outcome = self._state.outcome
            if outcome is None or not outcome.done():
                return None
            if outcome.cancelled():
                return self._state.failure_origin
            error = outcome.exception()
            if error is None:
                return None
            return FailureOrigin(self, error)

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
            invalidation.replace_declared(self._state, _declared_states(dependencies))
            self._state.invalidate_locked()
        invalidation.invalidate_dependents(self._state)
        return self

    def reset_arguments(self) -> "RecursiveFuture":
        with self._state.lock:
            arguments = dict(self._state.default_arguments)
            dependencies = Arguments.dependencies_of(arguments, self.is_dependency)
            self._state.arguments = arguments
            self._state.dependencies = dependencies
            self._state.revision += 1
            invalidation.replace_declared(self._state, _declared_states(dependencies))
            self._state.invalidate_locked()
        invalidation.invalidate_dependents(self._state)
        return self

    def override(self, **named) -> "RecursiveFuture":
        Arguments.reject_reserved(named)
        with self._state.lock:
            merged = Arguments.merge_named(self.function, self._state.arguments, named)
            dependencies = Arguments.dependencies_of(merged, self.is_dependency)
            self._state.arguments = merged
            self._state.dependencies = dependencies
            self._state.revision += 1
            invalidation.replace_declared(self._state, _declared_states(dependencies))
            self._state.invalidate_locked()
        invalidation.invalidate_dependents(self._state)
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
            invalidation.replace_declared(self._state, _declared_states(dependencies))
            self._state.invalidate_locked()
        invalidation.invalidate_dependents(self._state)
        return self

    def clear_state(self) -> "RecursiveFuture":
        """Clear the stored run outcome and origin; stale settlements are ignored."""
        with self._state.lock:
            self._state.invalidate_locked()
        return self

    # ------------------------------------------------------------ #
    # Policy mutation (invalidates stored outcome and origin)
    # ------------------------------------------------------------ #
    def override_policy(
        self,
        *,
        timeout=_UNSET,
        retries=_UNSET,
        retry_delay=_UNSET,
    ) -> "RecursiveFuture":
        with self._state.lock:
            current = self._state.policy
            policy = AttemptPolicy(
                timeout=current.timeout if timeout is _UNSET else timeout,
                retries=current.retries if retries is _UNSET else retries,
                retry_delay=current.retry_delay if retry_delay is _UNSET else retry_delay,
                on_attempt=current.on_attempt,
            )
            self._state.policy = policy
            self._state.revision += 1
            self._state.invalidate_locked()
        invalidation.invalidate_dependents(self._state)
        return self

    def reset_policy(self) -> "RecursiveFuture":
        with self._state.lock:
            self._state.policy = self._state.default_policy
            self._state.revision += 1
            self._state.invalidate_locked()
        invalidation.invalidate_dependents(self._state)
        return self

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
        execution, generation, outcome = self._step.start_execution()
        execution.fire_start()
        try:
            args, kwargs = self._resolve_direct_arguments()
        except BaseException as exc:
            exc = normalise_exception(exc)
            self._step.settle_failure(outcome, generation, exc)
            execution.finish_lifecycle(exc)
            return outcome.result()
        run_attempts(self._step, execution, outcome, generation, args, kwargs)
        return outcome.result()
