"""Per-evaluation state: entries, claims, waits, resolution, and cancellation."""

import concurrent.futures
import threading
from contextlib import contextmanager

from .claims import StepClaims
from .core import FailureOrigin, FutureBase
from .engine import run_attempts
from .errors import BusyStepError, CycleError
from .outcome import Outcome, normalise_exception


class _PlainResolution:
    def __init__(self, root_future):
        self.root_future = root_future
        self.resolved = Outcome()


class _Entry:
    def __init__(self, evaluation, node, resolved):
        self.evaluation = evaluation
        self.node = node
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


class Evaluation:
    """One graph evaluation: isolated entries, claims, cancellation, and result."""

    def __init__(self, pool, root, *, force=False):
        self.pool = pool
        self.root = root
        self.force = force
        self._lock = threading.RLock()
        self._depth = 0
        self._deliveries = []
        self._submissions = []
        self._result = Outcome()
        self._entries = {}
        self._plain = {}
        self._waits = {}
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
                self._deliveries = []
                self._submissions = []
            self._lock.release()
            if flush:
                self._flush_actions(deliveries, submissions)

    def _flush_actions(self, deliveries, submissions) -> None:
        error = None
        for entry in submissions:
            try:
                self.pool._submit_worker(self, entry)
            except BaseException as exc:
                if error is None:
                    error = exc
        for outcome, delivery in deliveries:
            try:
                outcome._deliver(delivery)
            except BaseException as exc:
                if error is None:
                    error = exc
        if error is not None:
            raise error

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

    def cancel(self) -> bool:
        """Cancel this evaluation's pending work; running work finishes."""
        with self._locked():
            if self._closed:
                return False
            self._cancelled = True
            self._closed = True
            changed = False
            if not self._result.done() and self._commit_cancel_locked(self._result):
                changed = True
            if self._cancel_pending_locked():
                changed = True
            return changed

    def _cancel_before_start(self) -> None:
        with self._locked():
            if not self._result.done():
                self._commit_cancel_locked(self._result)

    # ------------------------------------------------------------ #
    # Evaluation startup and rejection
    # ------------------------------------------------------------ #
    def _start(self):
        try:
            self._ensure_entry(self.root, is_root=True)
        except BusyStepError as exc:
            self._reject(exc)
        except BaseException as exc:
            self._fail(normalise_exception(exc))

    def _reject(self, error):
        with self._locked():
            if self._rejected or self._cancelled:
                return
            self._rejected = True
            self._closed = True
            if not self._result.done():
                self._commit_exception_locked(self._result, error)
            self._cancel_pending_locked()

    def _fail(self, error):
        with self._locked():
            if self._result.done():
                return
            self._closed = True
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
            committed = entry.node._commit_cancelled(
                entry.raw, entry.generation, None
            )
            if committed is not None:
                self._deliveries.append(committed)
                changed = True
        if not entry.resolved.done() and self._commit_cancel_locked(entry.resolved):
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
    def _release_claim(self, entry):
        if entry.claimed:
            entry.claimed = False
            StepClaims.release(entry.node, self)

    def _entry_resolved_locked(self, entry):
        self._waits.pop(id(entry.node), None)
        self._release_claim(entry)

    def _entry_resolved(self, entry):
        with self._locked():
            self._entry_resolved_locked(entry)

    def _add_wait(self, source, target) -> bool:
        source_key = id(source.node)
        target_key = id(target.node)
        if source_key == target_key:
            return False
        waits = self._waits
        stack = [target_key]
        seen = set()
        while stack:
            key = stack.pop()
            if key == source_key:
                return False
            if key in seen:
                continue
            seen.add(key)
            stack.extend(waits.get(key, ()))
        waits.setdefault(source_key, set()).add(target_key)
        return True

    def _remove_wait(self, source, target):
        targets = self._waits.get(id(source.node))
        if targets is not None:
            targets.discard(id(target.node))
            if not targets:
                self._waits.pop(id(source.node), None)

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
            entry = _Entry(self, node, resolved)
            self._entries[id(node)] = entry
            resolved._add_internal_callback(
                lambda _outcome, e=entry: self._entry_resolved(e)
            )
            try:
                dependencies = tuple(node.dependencies)
                for dep in dependencies:
                    if isinstance(dep, FutureBase):
                        dep_entry = self._ensure_entry(dep)
                        entry.dep_sources.append((dep, dep_entry))
                    elif isinstance(dep, concurrent.futures.Future):
                        plain = self._ensure_plain(dep)
                        entry.dep_sources.append((dep, plain))
            except BaseException:
                entry.state = "settled"
                if not is_root and not entry.resolved.done():
                    self._commit_cancel_locked(entry.resolved)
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

    def _on_dependency_done(self, entry):
        with self._locked():
            if self._closed or entry.state != "waiting":
                return
            self._activate_entry(entry)

    def _activate_entry(self, entry):
        if entry.state != "waiting":
            return
        if self._closed or entry.resolved.done():
            return
        if not all(source.resolved.done() for _dep, source in entry.dep_sources):
            return
        for _dep, source in entry.dep_sources:
            outcome = source.resolved
            if outcome.cancelled():
                self._cancel_entry(entry, getattr(source, "origin", None))
                return
            exc = outcome.exception()
            if exc is not None:
                origin = getattr(source, "origin", None)
                if isinstance(exc, CycleError):
                    self._fail_entry(entry, exc, origin)
                else:
                    self._cancel_entry(entry, origin)
                return

        if not self.force:
            fresh = entry.node._fresh_outcome()
        else:
            fresh = None
        if fresh is not None:
            raw, generation, origin = fresh
            entry.raw = raw
            entry.generation = generation
            entry.origin = origin
            entry.state = "settled"
            entry.execution_started = True  # resolution is not cancellable pending work
            self._resolve_raw_entry(entry)
            return

        execution, generation, raw = entry.node._start_execution()
        entry.execution = execution
        entry.generation = generation
        entry.raw = raw
        entry.arguments = entry.node._snapshot_arguments()
        entry.dependency_values = {
            dep: source.resolved for dep, source in entry.dep_sources
        }
        entry.state = "queued"
        raw._add_internal_callback(lambda _outcome, e=entry: self._on_raw_done(e))
        self._submissions.append(entry)

    def _worker_start(self, entry):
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

    def _run_entry(self, entry):
        if not self._worker_start(entry):
            return
        execution = entry.execution
        execution.fire_start()
        try:
            def resolve_dependency(dep):
                return entry.dependency_values[dep].result()

            args, kwargs = entry.node._resolve_pool_arguments(
                entry.arguments, resolve_dependency
            )
        except BaseException as exc:
            exc = normalise_exception(exc)
            try:
                entry.node._settle_failure(entry.raw, entry.generation, exc)
            finally:
                execution.finish_lifecycle(exc)
            return
        run_attempts(entry.node, execution, entry.raw, entry.generation, args, kwargs)

    # ------------------------------------------------------------ #
    # Raw outcome and resolution
    # ------------------------------------------------------------ #
    def _on_raw_done(self, entry):
        with self._locked():
            if entry.state == "settled":
                return
            entry.state = "settled"
            entry.execution_started = True
            if self._closed or self._cancelled or self._rejected:
                self._commit_cancel_locked(entry.resolved)
                self._entry_resolved_locked(entry)
                return
            self._resolve_raw_entry(entry)

    def _resolve_raw_entry(self, entry):
        raw = entry.raw
        if raw is None:
            self._commit_cancel_locked(entry.resolved)
            self._entry_resolved_locked(entry)
            return
        if raw.cancelled():
            entry.origin = entry.origin if entry.origin is not None else entry.node.failure_origin
            self._commit_cancel_locked(entry.resolved)
            self._entry_resolved_locked(entry)
            return
        try:
            exc = raw.exception()
            if exc is not None:
                entry.origin = FailureOrigin(entry.node, exc)
                self._commit_exception_locked(entry.resolved, exc)
                self._entry_resolved_locked(entry)
                return
            value = raw.result()
        except BaseException as exc:
            exc = normalise_exception(exc)
            entry.origin = FailureOrigin(entry.node, exc)
            self._commit_exception_locked(entry.resolved, exc)
            self._entry_resolved_locked(entry)
            return
        entry.origin = None
        self._resolve_value(entry, value, {id(entry.node)})

    def _cancel_entry(self, entry, origin):
        if entry.state != "waiting":
            return
        generation, outcome = entry.node._begin_outcome()
        entry.raw = outcome
        entry.generation = generation
        entry.origin = origin
        entry.execution_started = True
        entry.state = "settled"
        committed = entry.node._commit_cancelled(outcome, generation, origin)
        if committed is not None:
            self._deliveries.append(committed)
        self._commit_cancel_locked(entry.resolved)
        self._entry_resolved_locked(entry)

    def _fail_entry(self, entry, error, origin):
        if entry.state != "waiting":
            return
        generation, outcome = entry.node._begin_outcome()
        entry.raw = outcome
        entry.generation = generation
        entry.origin = origin
        entry.execution_started = True
        entry.state = "settled"
        committed = entry.node._commit_failure(outcome, generation, error)
        if committed is not None:
            self._deliveries.append(committed)
        self._commit_exception_locked(entry.resolved, error)
        self._entry_resolved_locked(entry)

    def _resolve_value(self, entry, value, visited):
        if entry.resolved.done():
            self._entry_resolved_locked(entry)
            return
        if isinstance(value, FutureBase):
            self._follow_returned_node(entry, value)
            return
        if isinstance(value, concurrent.futures.Future):
            self._follow_returned_plain(entry, value, visited)
            return
        self._commit_result_locked(entry.resolved, value)
        self._entry_resolved_locked(entry)

    def _follow_returned_node(self, entry, target_node):
        try:
            target = self._ensure_entry(target_node)
        except BusyStepError as exc:
            self._reject(exc)
            self._commit_cancel_locked(entry.resolved)
            self._entry_resolved_locked(entry)
            return
        except BaseException as exc:
            self._fail(normalise_exception(exc))
            self._commit_cancel_locked(entry.resolved)
            self._entry_resolved_locked(entry)
            return
        if self._closed or self._cancelled or self._rejected:
            self._commit_cancel_locked(entry.resolved)
            self._entry_resolved_locked(entry)
            return
        if not self._add_wait(entry, target):
            entry.origin = None
            self._commit_exception_locked(
                entry.resolved, CycleError("dependency cycle detected")
            )
            self._entry_resolved_locked(entry)
            return
        if target.resolved.done():
            self._remove_wait(entry, target)
            self._propagate_resolution(entry, target)
            return
        target.resolved._add_internal_callback(
            lambda _outcome, e=entry, t=target: self._on_target_resolved(e, t)
        )

    def _on_target_resolved(self, entry, target):
        with self._locked():
            self._remove_wait(entry, target)
            if entry.resolved.done():
                return
            if self._closed or self._cancelled or self._rejected:
                self._commit_cancel_locked(entry.resolved)
                self._entry_resolved_locked(entry)
                return
            self._propagate_resolution(entry, target)

    def _propagate_resolution(self, entry, target):
        outcome = target.resolved
        if outcome.cancelled():
            entry.origin = getattr(target, "origin", None)
            self._commit_cancel_locked(entry.resolved)
            self._entry_resolved_locked(entry)
            return
        try:
            exc = outcome.exception()
        except BaseException as err:
            entry.origin = getattr(target, "origin", None)
            self._commit_exception_locked(entry.resolved, normalise_exception(err))
            self._entry_resolved_locked(entry)
            return
        if exc is not None:
            entry.origin = getattr(target, "origin", None)
            self._commit_exception_locked(entry.resolved, exc)
            self._entry_resolved_locked(entry)
            return
        value = outcome.result()
        self._resolve_value(entry, value, {id(entry.node), id(target.node)})

    def _follow_returned_plain(self, entry, future, visited):
        key = id(future)
        if key in visited:
            entry.origin = None
            self._commit_exception_locked(
                entry.resolved, CycleError("dependency cycle detected")
            )
            self._entry_resolved_locked(entry)
            return
        next_visited = visited | {key}

        def on_done(_completed):
            with self._locked():
                if entry.resolved.done():
                    return
                if self._closed or self._cancelled or self._rejected:
                    self._commit_cancel_locked(entry.resolved)
                    self._entry_resolved_locked(entry)
                    return
                if future.cancelled():
                    entry.origin = None
                    self._commit_cancel_locked(entry.resolved)
                    self._entry_resolved_locked(entry)
                    return
                try:
                    exc = future.exception()
                    if exc is not None:
                        entry.origin = None
                        self._commit_exception_locked(entry.resolved, exc)
                        self._entry_resolved_locked(entry)
                        return
                    value = future.result()
                except BaseException as err:
                    entry.origin = None
                    self._commit_exception_locked(
                        entry.resolved, normalise_exception(err)
                    )
                    self._entry_resolved_locked(entry)
                    return
                self._resolve_value(entry, value, next_visited)

        future.add_done_callback(on_done)

    # ------------------------------------------------------------ #
    # Plain future dependencies
    # ------------------------------------------------------------ #
    def _ensure_plain(self, future):
        with self._locked():
            state = self._plain.get(id(future))
            if state is not None and state.root_future is future:
                return state
            state = _PlainResolution(future)
            self._plain[id(future)] = state
        self._follow_plain_chain(future, state.resolved, {id(future)})
        return state

    def _follow_plain_chain(self, future, resolved, visited):
        def on_done(_completed):
            with self._locked():
                if resolved.done():
                    return
                if future.cancelled():
                    self._commit_cancel_locked(resolved)
                    return
                try:
                    exc = future.exception()
                    if exc is not None:
                        self._commit_exception_locked(resolved, exc)
                        return
                    value = future.result()
                except BaseException as err:
                    self._commit_exception_locked(resolved, normalise_exception(err))
                    return
                if isinstance(value, concurrent.futures.Future):
                    key = id(value)
                    if key in visited:
                        self._commit_exception_locked(
                            resolved, CycleError("dependency cycle detected")
                        )
                        return
                    self._follow_plain_chain(value, resolved, visited | {key})
                    return
                self._commit_result_locked(resolved, value)

        future.add_done_callback(on_done)
