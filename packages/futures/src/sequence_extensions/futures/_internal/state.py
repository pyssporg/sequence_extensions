"""Atomic per-step state: outcome, metadata, arguments, and execution reference."""

import threading

from . import invalidation
from .core import FutureBase
from .outcome import Outcome, normalise_exception


class StepState:
    """All mutable state of one step, guarded by one re-entrant lock."""

    def __init__(self):
        self.lock = threading.RLock()
        self.revision = 0
        self.generation = 0
        self.outcome = None
        self.outcome_revision = None
        self.outcome_dependencies = None
        self.outcome_returned_signature = None
        self.returned_dependency = None
        self.failure_origin = None
        self.execution = None
        self.execution_generation = None
        self.arguments = {}
        self.dependencies = []
        self.default_arguments = {}
        self.policy = None
        self.default_policy = None

    # ------------------------------------------------------------ #
    # Revision / generation / outcome lifecycle
    # ------------------------------------------------------------ #
    def invalidate_locked(self) -> None:
        self.generation += 1
        self.outcome = None
        self.outcome_revision = None
        self.outcome_dependencies = None
        self.outcome_returned_signature = None
        self.failure_origin = None
        self.execution = None
        self.execution_generation = None

    def begin_outcome_locked(self):
        self.generation += 1
        outcome = Outcome()
        self.outcome = outcome
        self.outcome_revision = None
        self.outcome_dependencies = None
        self.outcome_returned_signature = None
        self.failure_origin = None
        self.returned_dependency = None
        invalidation.set_returned(self, None)
        return self.generation, outcome

    def dependency_signatures_locked(self) -> tuple:
        signatures = []
        for dep in self.dependencies:
            if isinstance(dep, FutureBase):
                signatures.append((id(dep), dep.generation))
            else:
                signatures.append((id(dep),))
        return tuple(signatures)

    def returned_signature_locked(self):
        returned = self.returned_dependency
        if isinstance(returned, FutureBase):
            return (id(returned), returned.generation)
        return None

    def _outcome_is_current_locked(self) -> bool:
        outcome = self.outcome
        if outcome is None or not outcome.done():
            return False
        if self.outcome_revision != self.revision:
            return False
        if self.outcome_dependencies != self.dependency_signatures_locked():
            return False
        return self.outcome_returned_signature == self.returned_signature_locked()

    def fresh_outcome(self):
        with self.lock:
            if not self._outcome_is_current_locked():
                return None
            return self.outcome, self.generation, self.failure_origin

    # ------------------------------------------------------------ #
    # Atomic settlement: metadata and outcome cell commit under one lock
    # ------------------------------------------------------------ #
    def _commit_result_metadata_locked(self, outcome, generation, value) -> None:
        if generation != self.generation or self.outcome is not outcome:
            return
        returned = value if isinstance(value, FutureBase) else None
        self.returned_dependency = returned
        invalidation.set_returned(
            self, invalidation.state_of(returned) if returned is not None else None
        )
        self.outcome_revision = self.revision
        self.outcome_dependencies = self.dependency_signatures_locked()
        self.outcome_returned_signature = self.returned_signature_locked()
        self.failure_origin = None

    def _commit_failure_metadata_locked(self, outcome, generation) -> None:
        if generation != self.generation or self.outcome is not outcome:
            return
        self.returned_dependency = None
        invalidation.set_returned(self, None)
        self.outcome_revision = self.revision
        self.outcome_dependencies = self.dependency_signatures_locked()
        self.outcome_returned_signature = None
        self.failure_origin = None

    def _commit_cancelled_metadata_locked(self, outcome, generation, origin) -> None:
        if generation != self.generation or self.outcome is not outcome:
            return
        self.returned_dependency = None
        invalidation.set_returned(self, None)
        self.outcome_revision = self.revision
        self.outcome_dependencies = self.dependency_signatures_locked()
        self.outcome_returned_signature = None
        self.failure_origin = origin

    def commit_result(self, outcome, generation, value):
        with self.lock:
            delivery = outcome._commit_result(
                value,
                lambda: self._commit_result_metadata_locked(outcome, generation, value),
            )
        if delivery is None:
            return None
        return outcome, delivery

    def settle_result(self, outcome, generation, value) -> bool:
        committed = self.commit_result(outcome, generation, value)
        if committed is None:
            return False
        committed_outcome, delivery = committed
        committed_outcome._deliver(delivery)
        return True

    def commit_failure(self, outcome, generation, error):
        error = normalise_exception(error)
        with self.lock:
            delivery = outcome._commit_exception(
                error,
                lambda: self._commit_failure_metadata_locked(outcome, generation),
            )
        if delivery is None:
            return None
        return outcome, delivery

    def settle_failure(self, outcome, generation, error):
        error = normalise_exception(error)
        committed = self.commit_failure(outcome, generation, error)
        if committed is not None:
            committed_outcome, delivery = committed
            committed_outcome._deliver(delivery)
        return error

    def commit_cancelled(self, outcome, generation, origin):
        with self.lock:
            result = outcome._commit_cancel(
                only_pending=False,
                on_commit=lambda: self._commit_cancelled_metadata_locked(
                    outcome, generation, origin
                ),
            )
            if result is None:
                return None
            _was_running, delivery = result
        return outcome, delivery

    def settle_cancelled(self, outcome, generation, origin) -> bool:
        committed = self.commit_cancelled(outcome, generation, origin)
        if committed is None:
            return False
        committed_outcome, delivery = committed
        committed_outcome._deliver(delivery)
        return True

    def cancel_current(self, origin):
        with self.lock:
            outcome = self.outcome
            if outcome is None or outcome.done():
                return None
            generation = self.generation
            execution = self.execution if self.execution_generation == generation else None
            proc = execution.request_cancel() if execution is not None else None
            result = outcome._commit_cancel(
                only_pending=False,
                on_commit=lambda: self._commit_cancelled_metadata_locked(
                    outcome, generation, origin
                ),
            )
            if result is None:
                return None
            _was_running, delivery = result
        outcome._deliver(delivery)
        return execution, proc
