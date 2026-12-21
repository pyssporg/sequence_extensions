"""Narrow internal interface over one step's state, execution, and arguments."""

import concurrent.futures

from .core import FutureBase
from .engine import Execution

__all__ = ["StepInterface", "step_of"]


def _safe_hook(callback, *args) -> None:
    if callback is None:
        return
    try:
        callback(*args)
    except BaseException:
        pass


class StepInterface:
    """Internal seam between a public step and the engine, evaluation, and resolver."""

    def __init__(
        self,
        node,
        state,
        *,
        policy,
        process,
        on_start,
        on_end,
        on_error,
        on_resolved=None,
    ):
        self.node = node
        self.state = state
        self.process = process
        self.on_start = on_start
        self.on_end = on_end
        self.on_error = on_error
        self.on_resolved = on_resolved
        with state.lock:
            state.policy = policy
            state.default_policy = policy

    @property
    def function(self):
        return self.node.function

    @property
    def policy(self):
        return self.snapshot_policy()

    def snapshot_policy(self):
        with self.state.lock:
            return self.state.policy

    # ------------------------------------------------------------ #
    # Outcome lifecycle
    # ------------------------------------------------------------ #
    def fresh_outcome(self):
        return self.state.fresh_outcome()

    def start_execution(self):
        with self.state.lock:
            generation, outcome = self.state.begin_outcome_locked()
            execution = Execution(self, policy=self.state.policy)
            self.state.execution = execution
            self.state.execution_generation = generation
            return execution, generation, outcome

    def begin_outcome(self):
        with self.state.lock:
            return self.state.begin_outcome_locked()

    def settle_result(self, outcome, generation, value) -> bool:
        return self.state.settle_result(outcome, generation, value)

    def settle_failure(self, outcome, generation, error):
        return self.state.settle_failure(outcome, generation, error)

    def commit_cancelled(self, outcome, generation, origin):
        return self.state.commit_cancelled(outcome, generation, origin)

    def commit_failure(self, outcome, generation, error):
        return self.state.commit_failure(outcome, generation, error)

    # ------------------------------------------------------------ #
    # Lifecycle hooks
    # ------------------------------------------------------------ #
    def fire_start(self) -> None:
        _safe_hook(self.on_start, self.node)

    def fire_end(self, error=None) -> None:
        if error is not None:
            _safe_hook(self.on_error, self.node, error)
        _safe_hook(self.on_end, self.node)

    def fire_resolved(self, status, value, error, origin) -> None:
        _safe_hook(self.on_resolved, self.node, status, value, error, origin)

    # ------------------------------------------------------------ #
    # Arguments
    # ------------------------------------------------------------ #
    def snapshot_arguments(self) -> dict:
        with self.state.lock:
            return dict(self.state.arguments)

    def resolve_pool_arguments(self, arguments, resolve_dependency):
        pos = {key: value for key, value in arguments.items() if isinstance(key, int)}
        kw = {key: value for key, value in arguments.items() if not isinstance(key, int)}

        def materialize(value):
            if isinstance(value, (FutureBase, concurrent.futures.Future)):
                return resolve_dependency(value)
            return value

        args = [materialize(pos[key]) for key in sorted(pos)]
        kwargs = {key: materialize(value) for key, value in kw.items()}
        return args, kwargs


def step_of(node) -> StepInterface:
    """Return the internal step interface attached to a public step."""
    return node._step
