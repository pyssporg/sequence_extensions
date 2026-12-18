"""The future surface: one step and its own state."""

import concurrent.futures
import threading

from ._internal.arguments import Arguments
from ._internal.engine import Execution, run_attempts
from ._internal.errors import UnavailableInputError
from ._internal.outcome import Outcome, normalise_exception
from ._internal.policy import AttemptPolicy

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


class RecursiveFuture:
    """One step in a recursive dependency graph.

    The step owns its callable, inputs, attempt policy, lifecycle hooks, and
    its latest raw outcome.  It does not schedule a graph or resolve returned
    work; that belongs to :class:`RecursivePool`.
    """

    @staticmethod
    def is_dependency(value) -> bool:
        """Whether ``value`` is a step or plain Future dependency."""
        return isinstance(value, (RecursiveFuture, concurrent.futures.Future))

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
        self._lock = threading.RLock()
        self.arguments = Arguments.build_arguments(positional, kwargs)
        self.dependencies = Arguments.dependencies_of(self.arguments, self.is_dependency)
        self._default_arguments = dict(self.arguments)
        self._process = bool(process)
        self._policy = resolved_policy
        self._on_start = on_start
        self._on_end = on_end
        self._on_error = on_error
        self._guard = guard

        self._revision = 0
        self._generation = 0
        self._outcome = None
        self._outcome_revision = None
        self._outcome_dependencies = None
        self._outcome_returned_signature = None
        self._returned_dependency = None
        self._failure_origin = None
        self._execution = None
        self._execution_generation = None

    # ------------------------------------------------------------ #
    # Read-only introspection
    # ------------------------------------------------------------ #
    @property
    def revision(self) -> int:
        return self._revision

    @property
    def generation(self) -> int:
        with self._lock:
            return self._generation

    @property
    def declared_dependencies(self) -> tuple:
        """Declared dependencies that are graph steps (plain futures omitted)."""
        with self._lock:
            return tuple(dep for dep in self.dependencies if isinstance(dep, RecursiveFuture))

    @property
    def returned_dependency(self):
        with self._lock:
            return self._returned_dependency

    @property
    def failure_origin(self):
        """The failed step behind the current cancellation, when one exists."""
        with self._lock:
            outcome = self._outcome
            if outcome is None or not outcome.cancelled():
                return None
            return self._failure_origin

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
    def _invalidate_outcome_locked(self) -> None:
        self._generation += 1
        self._outcome = None
        self._outcome_revision = None
        self._outcome_dependencies = None
        self._outcome_returned_signature = None
        self._failure_origin = None
        self._execution = None
        self._execution_generation = None

    def override_arguments(self, *args, **kwargs) -> "RecursiveFuture":
        Arguments.reject_reserved(kwargs)
        arguments = Arguments.build_arguments(args, kwargs)
        dependencies = Arguments.dependencies_of(arguments, self.is_dependency)
        with self._lock:
            self.arguments = arguments
            self.dependencies = dependencies
            self._revision += 1
            self._invalidate_outcome_locked()
        return self

    def reset_arguments(self) -> "RecursiveFuture":
        with self._lock:
            arguments = dict(self._default_arguments)
            dependencies = Arguments.dependencies_of(arguments, self.is_dependency)
            self.arguments = arguments
            self.dependencies = dependencies
            self._revision += 1
            self._invalidate_outcome_locked()
        return self

    def override(self, **named) -> "RecursiveFuture":
        Arguments.reject_reserved(named)
        with self._lock:
            merged = Arguments.merge_named(self.function, self.arguments, named)
            dependencies = Arguments.dependencies_of(merged, self.is_dependency)
            self.arguments = merged
            self.dependencies = dependencies
            self._revision += 1
            self._invalidate_outcome_locked()
        return self

    def reset_input(self, name) -> "RecursiveFuture":
        Arguments.reject_reserved({name: None})
        with self._lock:
            reset = Arguments.reset_named(
                self.function, self.arguments, self._default_arguments, name
            )
            dependencies = Arguments.dependencies_of(reset, self.is_dependency)
            self.arguments = reset
            self.dependencies = dependencies
            self._revision += 1
            self._invalidate_outcome_locked()
        return self

    def clear_state(self) -> "RecursiveFuture":
        """Clear the stored run outcome and origin; stale settlements are ignored."""
        with self._lock:
            self._generation += 1
            self._outcome = None
            self._outcome_revision = None
            self._outcome_dependencies = None
            self._outcome_returned_signature = None
            self._failure_origin = None
            self._execution = None
            self._execution_generation = None
        return self

    # ------------------------------------------------------------ #
    # Outcome state helpers
    # ------------------------------------------------------------ #
    def _dependency_signatures_locked(self) -> tuple:
        signatures = []
        for dep in self.dependencies:
            if isinstance(dep, RecursiveFuture):
                signatures.append((id(dep), dep.generation))
            else:
                signatures.append((id(dep),))
        return tuple(signatures)

    def _returned_signature_locked(self):
        returned = self._returned_dependency
        if isinstance(returned, RecursiveFuture):
            return (id(returned), returned.generation)
        return None

    def _outcome_is_current(self) -> bool:
        with self._lock:
            outcome = self._outcome
            if outcome is None or not outcome.done():
                return False
            if self._outcome_revision != self._revision:
                return False
            if self._outcome_dependencies != self._dependency_signatures_locked():
                return False
            return self._outcome_returned_signature == self._returned_signature_locked()

    def _begin_execution_locked(self):
        self._generation += 1
        outcome = Outcome()
        self._outcome = outcome
        self._outcome_revision = None
        self._outcome_dependencies = None
        self._outcome_returned_signature = None
        self._failure_origin = None
        self._returned_dependency = None
        return self._generation, outcome

    def _start_execution(self):
        with self._lock:
            generation, outcome = self._begin_execution_locked()
            execution = Execution(self)
            self._execution = execution
            self._execution_generation = generation
            return execution, generation, outcome

    def _begin_outcome(self):
        with self._lock:
            return self._begin_execution_locked()

    def _record_result(self, outcome, generation, value) -> bool:
        with self._lock:
            if generation != self._generation or self._outcome is not outcome:
                return False
            if outcome.cancelled():
                return False
            returned = value if isinstance(value, RecursiveFuture) else None
            self._returned_dependency = returned
            self._outcome_revision = self._revision
            self._outcome_dependencies = self._dependency_signatures_locked()
            self._outcome_returned_signature = self._returned_signature_locked()
            self._failure_origin = None
            return True

    def _record_failure(self, outcome, generation, error) -> bool:
        with self._lock:
            if generation != self._generation or self._outcome is not outcome:
                return False
            self._returned_dependency = None
            self._outcome_revision = self._revision
            self._outcome_dependencies = self._dependency_signatures_locked()
            self._outcome_returned_signature = None
            self._failure_origin = None
            return True

    def _record_cancelled(self, outcome, generation, origin) -> bool:
        with self._lock:
            if generation != self._generation or self._outcome is not outcome:
                return False
            self._returned_dependency = None
            self._outcome_revision = self._revision
            self._outcome_dependencies = self._dependency_signatures_locked()
            self._outcome_returned_signature = None
            self._failure_origin = origin
            return True

    def _settle_cancelled(self, outcome, generation, origin) -> None:
        outcome.force_cancel()
        self._record_cancelled(outcome, generation, origin)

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
        with self._lock:
            execution = self._execution
        if execution is not None:
            execution.finish_lifecycle(None)

    # ------------------------------------------------------------ #
    # Result access and cancellation
    # ------------------------------------------------------------ #
    def result(self, timeout=None):
        with self._lock:
            outcome = self._outcome
        if self._guard is not None and (outcome is None or not outcome.done()):
            self._guard(self)
        if outcome is None:
            raise RuntimeError(
                "RecursiveFuture has no current outcome; run it or evaluate its graph"
            )
        return outcome.result(timeout=timeout)

    def exception(self, timeout=None):
        with self._lock:
            outcome = self._outcome
        if self._guard is not None and (outcome is None or not outcome.done()):
            self._guard(self)
        if outcome is None:
            raise RuntimeError(
                "RecursiveFuture has no current outcome; run it or evaluate its graph"
            )
        return outcome.exception(timeout=timeout)

    def done(self) -> bool:
        with self._lock:
            outcome = self._outcome
        return outcome is not None and outcome.done()

    def cancelled(self) -> bool:
        with self._lock:
            outcome = self._outcome
        return outcome is not None and outcome.cancelled()

    def succeeded(self) -> bool:
        with self._lock:
            outcome = self._outcome
        if outcome is None or not outcome.done() or outcome.cancelled():
            return False
        return outcome.exception() is None

    def add_done_callback(self, fn) -> None:
        with self._lock:
            outcome = self._outcome
        if outcome is None:
            raise RuntimeError("RecursiveFuture has no current outcome")
        outcome.add_done_callback(lambda _outcome: fn(self))

    def cancel(self) -> bool:
        with self._lock:
            outcome = self._outcome
            generation = self._generation
            execution = (
                self._execution if self._execution_generation == generation else None
            )
        if outcome is None or outcome.done():
            return False
        was_running = outcome.running()
        if was_running:
            if not outcome.force_cancel():
                return False
            self._record_cancelled(outcome, generation, None)
            if execution is not None:
                execution.cancel()
            return True
        if not outcome.cancel():
            return False
        self._record_cancelled(outcome, generation, None)
        if execution is not None:
            execution.finish_lifecycle(None)
        return True

    # ------------------------------------------------------------ #
    # Direct execution
    # ------------------------------------------------------------ #
    @staticmethod
    def _settled_value(value, key):
        if isinstance(value, RecursiveFuture):
            if not value.done() or value.cancelled():
                raise UnavailableInputError(f"input {key!r} is not a settled value")
            try:
                resolved = value.result()
            except BaseException as exc:
                raise UnavailableInputError(
                    f"input {key!r} is not a settled value"
                ) from exc
            if isinstance(resolved, (RecursiveFuture, concurrent.futures.Future)):
                raise UnavailableInputError(f"input {key!r} is not a settled value")
            return resolved
        if isinstance(value, concurrent.futures.Future):
            if not value.done() or value.cancelled():
                raise UnavailableInputError(f"input {key!r} is not a settled value")
            try:
                resolved = value.result()
            except BaseException as exc:
                raise UnavailableInputError(
                    f"input {key!r} is not a settled value"
                ) from exc
            if isinstance(resolved, (RecursiveFuture, concurrent.futures.Future)):
                raise UnavailableInputError(f"input {key!r} is not a settled value")
            return resolved
        return value

    def _resolve_direct_arguments(self):
        with self._lock:
            arguments = dict(self.arguments)
        pos = {key: value for key, value in arguments.items() if isinstance(key, int)}
        kw = {key: value for key, value in arguments.items() if not isinstance(key, int)}
        args = [self._settled_value(pos[key], key) for key in sorted(pos)]
        kwargs = {key: self._settled_value(value, key) for key, value in kw.items()}
        return args, kwargs

    def run(self):
        """Execute this step directly and freshly; return its exact raw result."""
        with self._lock:
            execution, generation, outcome = self._start_execution()
        execution.fire_start()
        try:
            args, kwargs = self._resolve_direct_arguments()
        except BaseException as exc:
            exc = normalise_exception(exc)
            outcome.set_exception(exc)
            self._record_failure(outcome, generation, exc)
            execution.finish_lifecycle(exc)
            return outcome.result()
        run_attempts(self, execution, outcome, generation, args, kwargs)
        return outcome.result()

    # ------------------------------------------------------------ #
    # Internal pool helpers
    # ------------------------------------------------------------ #
    def _snapshot_arguments(self) -> dict:
        with self._lock:
            return dict(self.arguments)

    def _resolve_pool_arguments(self, arguments, resolve_dependency):
        pos = {key: value for key, value in arguments.items() if isinstance(key, int)}
        kw = {key: value for key, value in arguments.items() if not isinstance(key, int)}

        def materialize(value):
            if isinstance(value, (RecursiveFuture, concurrent.futures.Future)):
                return resolve_dependency(value)
            return value

        args = [materialize(pos[key]) for key in sorted(pos)]
        kwargs = {key: materialize(value) for key, value in kw.items()}
        return args, kwargs
