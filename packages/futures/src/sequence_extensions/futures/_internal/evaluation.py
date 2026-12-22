"""Per-evaluation state: entries, claims, scheduling, cancellation, and result."""

import concurrent.futures
import threading
from contextlib import contextmanager

from .claims import StepClaims
from .core import FutureBase
from .engine import run_attempts
from .errors import BusyStepError, CycleError
from .outcome import Outcome, normalise_exception
from .resolution import Resolver, read_future
from .step import step_of


class Entry:
    """Evaluation-local scheduling and resolution state for one step."""

    def __init__(self, node, resolved):
        self.node = node
        self.step = step_of(node)
        self.resolved = resolved
        self.state = "waiting"
        self.claimed = True
        self.raw = None
        self.generation = None
        self.execution = None
        self.origin = None
        self.dep_sources = []
        self.attached = set()
        self.arguments = None
        self.dependency_values = {}
        self.execution_started = False
        self.physical_done = False
        self.worker_future = None
        self.notified = False


class EvaluationTransitions:
    """Narrow locked boundary from the resolver into one evaluation."""

    def __init__(self, evaluation):
        self._eval = evaluation

    def locked(self):
        return self._eval._locked()

    def stopping_locked(self) -> bool:
        evaluation = self._eval
        return evaluation._closed or evaluation._cancelled or evaluation._rejected

    def ensure_entry_locked(self, node):
        return self._eval._ensure_entry(node)

    def reject_locked(self, error) -> None:
        self._eval._reject(error)

    def fail_locked(self, error) -> None:
        self._eval._fail(error)

    def resolve_entry_locked(self, entry) -> None:
        self._eval._entry_resolved_locked(entry)

    def finish_result_locked(self, entry, value) -> None:
        self._eval._commit_result_locked(entry.resolved, value)
        self._eval._entry_resolved_locked(entry)

    def finish_cancel_locked(self, entry) -> None:
        self._eval._commit_cancel_locked(entry.resolved)
        self._eval._entry_resolved_locked(entry)

    def finish_exception_locked(self, entry, error) -> None:
        self._eval._commit_exception_locked(entry.resolved, error)
        self._eval._entry_resolved_locked(entry)

    def result_outcome_locked(self, outcome, value) -> None:
        self._eval._commit_result_locked(outcome, value)

    def cancel_outcome_locked(self, outcome) -> None:
        self._eval._commit_cancel_locked(outcome)

    def exception_outcome_locked(self, outcome, error) -> None:
        self._eval._commit_exception_locked(outcome, error)

    def queue_delivery_locked(self, committed) -> None:
        self._eval._deliveries.append(committed)


class Evaluation:
    """One graph evaluation: isolated entries, claims, cancellation, and result."""

    def __init__(self, dispatch, root, *, force=False):
        self._dispatch = dispatch
        self.root = root
        self.force = force
        self._lock = threading.RLock()
        self._depth = 0
        self._deliveries = []
        self._submissions = []
        self._notifications = []
        self._result = Outcome()
        self._entries = {}
        self._transition = EvaluationTransitions(self)
        self._resolution = Resolver(self._transition)
        self._root_waiter = None
        self._rejected = False
        self._cancelled = False
        self._closed = False

    # ------------------------------------------------------------ #
    # Locking and deferred callback/worker dispatch
    # ------------------------------------------------------------ #
    @contextmanager
    def _locked(self):
        self._lock.acquire()
        self._depth += 1
        try:
            yield
        finally:
            self._depth -= 1
            flush = self._depth == 0
            if flush:
                deliveries = self._deliveries
                submissions = self._submissions
                notifications = self._notifications
                self._deliveries = []
                self._submissions = []
                self._notifications = []
            self._lock.release()
            if flush:
                self._flush_actions(deliveries, submissions, notifications)

    def _flush_actions(self, deliveries, submissions, notifications) -> None:
        error = None
        for entry in submissions:
            try:
                future = self._dispatch(self, entry)
            except BaseException as exc:
                try:
                    self._submission_failed(entry, exc)
                except BaseException as inner:
                    if error is None:
                        error = inner
                continue
            try:
                if future is None:
                    self._submission_failed(entry)
                else:
                    self._observe_worker_future(entry, future)
            except BaseException as exc:
                if error is None:
                    error = exc
        for outcome, delivery in deliveries:
            try:
                outcome._deliver(delivery)
            except BaseException as exc:
                if error is None:
                    error = exc
        for callback in notifications:
            try:
                callback()
            except BaseException as exc:
                if error is None:
                    error = exc
        if error is not None:
            raise error

    def _observe_worker_future(self, entry, future) -> None:
        with self._locked():
            entry.worker_future = future
        future.add_done_callback(lambda f, e=entry: self._on_worker_done(e, f))

    def _on_worker_done(self, entry, future) -> None:
        if future.cancelled():
            with self._locked():
                if self._closed or self._cancelled or self._rejected or self._result.done():
                    return
                if entry.state == "queued" and (entry.raw is None or not entry.raw.done()):
                    self._cleanup_pending_entry_locked(entry)
            return
        try:
            exc = future.exception()
        except BaseException as err:
            exc = err
        if exc is None:
            return
        with self._locked():
            if self._closed or self._cancelled or self._rejected or self._result.done():
                return
            entry.worker_future = None
            raw = entry.raw
            generation = entry.generation
            step = entry.step
            error = normalise_exception(exc)
            self._fail(error)
        if raw is not None and not raw.done():
            try:
                step.settle_failure(raw, generation, error)
            except BaseException:
                pass

    # ------------------------------------------------------------ #
    # Public result surface
    # ------------------------------------------------------------ #
    def result(self, timeout=None):
        return self._result.result(timeout=timeout)

    def exception(self, timeout=None):
        return self._result.exception(timeout=timeout)

    def done(self) -> bool:
        return self._result.done()

    def cancelled(self) -> bool:
        return self._result.cancelled()

    def add_done_callback(self, fn) -> None:
        self._result.add_done_callback(lambda _outcome: fn(self))

    # ------------------------------------------------------------ #
    # Deferred outcome commits (callbacks delivered after unlock)
    # ------------------------------------------------------------ #
    def _commit_result_locked(self, outcome, value) -> bool:
        delivery = outcome._commit_result(value)
        if delivery is None:
            return False
        self._deliveries.append((outcome, delivery))
        return True

    def _commit_exception_locked(self, outcome, error) -> bool:
        delivery = outcome._commit_exception(error)
        if delivery is None:
            return False
        self._deliveries.append((outcome, delivery))
        return True

    def _commit_cancel_locked(self, outcome) -> bool:
        result = outcome._commit_cancel(only_pending=False)
        if result is None:
            return False
        _was_running, delivery = result
        self._deliveries.append((outcome, delivery))
        return True

    def _cancel_root_waiter_locked(self) -> None:
        waiter = self._root_waiter
        if waiter is not None:
            self._root_waiter = None
            waiter.cancel()

    def cancel(self) -> bool:
        """Cancel exactly this evaluation's unsettled entries and executions."""
        cancellations = []
        with self._locked():
            if self._closed:
                return False
            self._cancelled = True
            self._closed = True
            self._cancel_root_waiter_locked()
            changed = False
            for entry in list(self._entries.values()):
                if entry.resolved.done():
                    continue
                raw = entry.raw
                execution = entry.execution
                if execution is not None and raw is not None and not raw.done():
                    cancellations.append((execution, execution.request_cancel()))
                if self._cancel_entry_locked(entry):
                    changed = True
            if not self._result.done() and self._commit_cancel_locked(self._result):
                changed = True
        for execution, proc in cancellations:
            execution.complete_cancel(proc)
        return changed

    def _cancel_before_start(self) -> None:
        with self._locked():
            self._cancel_root_waiter_locked()
            if not self._result.done():
                self._commit_cancel_locked(self._result)

    # ------------------------------------------------------------ #
    # Evaluation startup and rejection
    # ------------------------------------------------------------ #
    def _on_root_claim_released(self) -> None:
        with self._locked():
            self._root_waiter = None
            if self._closed or self._cancelled or self._rejected or self._result.done():
                return
        self._start()

    def _start(self) -> None:
        with self._locked():
            if self._closed:
                return
            if self.force:
                claimed, waiter = StepClaims.claim_or_wait(
                    self.root, self, self._on_root_claim_released
                )
                self._root_waiter = waiter
                if not claimed:
                    return
            try:
                self._ensure_entry(self.root, is_root=True)
            except BusyStepError as exc:
                self._reject(exc)
            except BaseException as exc:
                self._fail(normalise_exception(exc))

    def _reject(self, error) -> None:
        with self._locked():
            if self._rejected or self._cancelled:
                return
            self._rejected = True
            self._closed = True
            self._cancel_root_waiter_locked()
            if not self._result.done():
                self._commit_exception_locked(self._result, error)
            self._cancel_pending_locked()

    def _fail(self, error) -> None:
        with self._locked():
            if self._result.done():
                return
            self._closed = True
            self._cancel_root_waiter_locked()
            self._commit_exception_locked(self._result, error)
            self._cancel_pending_locked()

    def _cleanup_pending_entry_locked(self, entry) -> bool:
        """One explicit cleanup path for unstarted pending entries."""
        if entry.execution_started or entry.state == "settled":
            return False
        changed = False
        was_queued = entry.state == "queued" and entry.raw is not None
        entry.state = "settled"
        if was_queued and not entry.raw.done():
            committed = entry.step.commit_cancelled(
                entry.raw, entry.generation, None
            )
            if committed is not None:
                self._deliveries.append(committed)
                changed = True
        if not entry.resolved.done() and self._commit_cancel_locked(entry.resolved):
            changed = True
        self._entry_resolved_locked(entry)
        return changed

    def _cancel_entry_locked(self, entry) -> bool:
        """Cancel one exact entry without touching newer node state."""
        if entry.resolved.done():
            return False
        changed = False
        entry.state = "settled"
        raw = entry.raw
        if raw is not None and not raw.done():
            committed = entry.step.commit_cancelled(raw, entry.generation, None)
            if committed is not None:
                self._deliveries.append(committed)
                changed = True
        if self._commit_cancel_locked(entry.resolved):
            changed = True
        self._entry_resolved_locked(entry)
        return changed

    def _cancel_pending_locked(self) -> bool:
        changed = False
        for entry in list(self._entries.values()):
            if self._cleanup_pending_entry_locked(entry):
                changed = True
        return changed

    def _submission_failed(self, entry, error=None) -> None:
        with self._locked():
            if error is not None:
                self._fail(normalise_exception(error))
            else:
                self._cleanup_pending_entry_locked(entry)

    # ------------------------------------------------------------ #
    # Claims and waits
    # ------------------------------------------------------------ #
    def _release_claim(self, entry) -> None:
        if entry.claimed:
            entry.claimed = False
            callbacks = StepClaims.release(entry.node, self)
            if callbacks:
                self._notifications.extend(callbacks)

    def _entry_resolved_locked(self, entry) -> None:
        self._resolution.drop_entry(entry)
        if not entry.execution_started or entry.physical_done:
            self._release_claim(entry)
        if entry.notified or not entry.resolved.done():
            return
        entry.notified = True
        seen = read_future(entry.resolved)
        status = {"value": "ok", "error": "error", "cancelled": "cancelled"}[seen.kind]
        origin = entry.origin
        step = entry.step
        self._notifications.append(
            lambda: step.fire_resolved(status, seen.value, seen.error, origin)
        )

    def _entry_resolved(self, entry) -> None:
        with self._locked():
            self._entry_resolved_locked(entry)

    def _execution_idle(self, entry) -> None:
        with self._locked():
            if entry.physical_done:
                return
            entry.physical_done = True
            if entry.resolved.done():
                self._release_claim(entry)

    # ------------------------------------------------------------ #
    # Entry creation and scheduling
    # ------------------------------------------------------------ #
    def _ensure_entry(self, node, *, is_root=False):
        with self._locked():
            existing = self._entries.get(id(node))
            if existing is not None:
                return existing
            if self._closed:
                raise RuntimeError("evaluation is closed")
            if not StepClaims.claim(node, self):
                raise BusyStepError(node)
            resolved = self._result if is_root else Outcome()
            entry = Entry(node, resolved)
            self._entries[id(node)] = entry
            resolved._add_internal_callback(
                lambda _outcome, e=entry: self._entry_resolved(e)
            )
            try:
                dependencies = tuple(node.dependencies)
                for dep in dependencies:
                    if isinstance(dep, FutureBase):
                        dep_entry = self._ensure_entry(dep)
                        self._resolution.add_dependency(entry, dep_entry)
                        entry.dep_sources.append((dep, dep_entry))
                    elif isinstance(dep, concurrent.futures.Future):
                        plain = self._resolution.ensure_plain(dep)
                        entry.dep_sources.append((dep, plain))
            except BaseException:
                entry.state = "settled"
                if not is_root and not entry.resolved.done():
                    self._commit_cancel_locked(entry.resolved)
                self._resolution.drop_entry(entry)
                self._release_claim(entry)
                raise
            for _dep, source in entry.dep_sources:
                outcome = source.resolved
                if outcome.done():
                    continue
                key = id(outcome)
                if key in entry.attached:
                    continue
                entry.attached.add(key)
                outcome._add_internal_callback(
                    lambda _outcome, e=entry: self._on_dependency_done(e)
                )
            self._activate_entry(entry)
            return entry

    def _on_dependency_done(self, entry) -> None:
        with self._locked():
            if self._closed or entry.state != "waiting":
                return
            self._activate_entry(entry)

    def _activate_entry(self, entry) -> None:
        if entry.state != "waiting":
            return
        if self._closed or entry.resolved.done():
            return
        if not all(source.resolved.done() for _dep, source in entry.dep_sources):
            return
        self._resolution.satisfy_dependencies(entry)
        for _dep, source in entry.dep_sources:
            seen = read_future(source.resolved)
            origin = getattr(source, "origin", None)
            if seen.kind == "cancelled":
                self._resolution.cancel_entry(entry, origin)
                return
            if seen.kind == "error":
                if isinstance(seen.error, CycleError):
                    self._resolution.fail_entry(entry, seen.error, origin)
                else:
                    self._resolution.cancel_entry(entry, origin)
                return

        if not self.force:
            fresh = entry.step.fresh_outcome()
        else:
            fresh = None
        if fresh is not None:
            raw, generation, origin = fresh
            entry.raw = raw
            entry.generation = generation
            entry.origin = origin
            entry.state = "settled"
            self._resolution.resolve_raw(entry)
            return

        execution, generation, raw = entry.step.start_execution()
        execution.set_idle_callback(lambda e=entry: self._execution_idle(e))
        entry.execution = execution
        entry.generation = generation
        entry.raw = raw
        entry.arguments = entry.step.snapshot_arguments()
        entry.dependency_values = {
            dep: source.resolved for dep, source in entry.dep_sources
        }
        entry.state = "queued"
        raw._add_internal_callback(lambda _outcome, e=entry: self._on_raw_done(e))
        self._submissions.append(entry)

    def _worker_start(self, entry) -> bool:
        with self._locked():
            if (
                self._closed
                or self._cancelled
                or entry.state != "queued"
                or entry.raw.done()
            ):
                return False
            entry.state = "running"
            entry.execution_started = True
            return True

    def _run_entry(self, entry) -> None:
        if not self._worker_start(entry):
            return
        execution = entry.execution
        try:
            if not execution.fire_start():
                return

            def resolve_dependency(dep):
                return entry.dependency_values[dep].result()

            try:
                args, kwargs = entry.step.resolve_pool_arguments(
                    entry.arguments, resolve_dependency
                )
            except BaseException as exc:
                exc = normalise_exception(exc)
                try:
                    entry.step.settle_failure(entry.raw, entry.generation, exc)
                finally:
                    execution.finish_lifecycle(exc)
                return
            run_attempts(entry.step, execution, entry.raw, entry.generation, args, kwargs)
        finally:
            execution.finish_attempt_loop()

    # ------------------------------------------------------------ #
    # Raw outcome and resolution
    # ------------------------------------------------------------ #
    def _on_raw_done(self, entry) -> None:
        with self._locked():
            if entry.state == "settled":
                return
            entry.state = "settled"
            if self._closed or self._cancelled or self._rejected:
                self._commit_cancel_locked(entry.resolved)
                self._entry_resolved_locked(entry)
                return
            self._resolution.resolve_raw(entry)
