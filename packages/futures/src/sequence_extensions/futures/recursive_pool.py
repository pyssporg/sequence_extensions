"""The pool surface: bounded graph evaluation and returned-work resolution."""

import atexit
import concurrent.futures
import threading
import weakref

from ._internal.claims import StepClaims
from ._internal.engine import run_attempts
from ._internal.errors import BusyStepError, CycleError
from ._internal.outcome import Outcome, normalise_exception
from .recursive_future import RecursiveFuture
from .recursive_graph import FailureOrigin, validate

__all__ = ["BusyStepError", "Evaluation", "RecursivePool"]

LIVE_POOLS = weakref.WeakSet()


class _PlainResolution:
    def __init__(self, root_future):
        self.root_future = root_future
        self.resolved = Outcome()
        self.started = False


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

    def claim_key(self):
        return id(self.resolved)


class Evaluation:
    """One graph evaluation: isolated entries, claims, cancellation, and result."""

    def __init__(self, pool, root, *, force=False):
        self.pool = pool
        self.root = root
        self.force = force
        self._lock = threading.RLock()
        self._result = Outcome()
        self._entries = {}
        self._plain = {}
        self._waits = {}
        self._rejected = False
        self._cancelled = False
        self._closed = False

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

    def outcome_for(self, step):
        """Return the resolved outcome for ``step`` in this evaluation, or None."""
        with self._lock:
            entry = self._entries.get(id(step))
            return entry.resolved if entry is not None else None

    def cancel(self) -> bool:
        """Cancel this evaluation's pending work; running work finishes."""
        changed = False
        with self._lock:
            if self._closed:
                return False
            self._cancelled = True
            self._closed = True
            if not self._result.done():
                self._result.force_cancel()
                changed = True
            for entry in list(self._entries.values()):
                if entry.state in ("waiting", "queued", "settled") and not entry.execution_started:
                    if not entry.resolved.done():
                        if entry.state == "queued" and entry.raw is not None:
                            entry.raw.force_cancel()
                            entry.node._record_cancelled(
                                entry.raw, entry.generation, None
                            )
                            entry.state = "settled"
                        entry.resolved.force_cancel()
                        changed = True
                    self._release_claim(entry)
                elif entry.state == "queued" and entry.raw is not None:
                    if not entry.raw.done():
                        entry.raw.force_cancel()
                        entry.node._record_cancelled(entry.raw, entry.generation, None)
                        entry.state = "settled"
                        changed = True
                    self._release_claim(entry)
                elif entry.state == "waiting":
                    if not entry.resolved.done():
                        entry.resolved.force_cancel()
                        changed = True
                    self._release_claim(entry)
        return changed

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
        with self._lock:
            if self._rejected or self._cancelled:
                return
            self._rejected = True
            self._closed = True
            if not self._result.done():
                self._result.set_exception(error)
            self._cancel_pending_locked()

    def _fail(self, error):
        with self._lock:
            if self._result.done():
                return
            self._closed = True
            self._result.set_exception(error)
            self._cancel_pending_locked()

    def _cancel_pending_locked(self):
        for entry in list(self._entries.values()):
            if entry.execution_started:
                continue
            if not entry.resolved.done():
                if entry.state == "queued" and entry.raw is not None:
                    if not entry.raw.done():
                        entry.raw.force_cancel()
                        entry.node._record_cancelled(
                            entry.raw, entry.generation, None
                        )
                    entry.state = "settled"
                entry.resolved.force_cancel()
            self._release_claim(entry)

    # ------------------------------------------------------------ #
    # Claims and waits
    # ------------------------------------------------------------ #
    def _release_claim(self, entry):
        if entry.claimed:
            entry.claimed = False
            StepClaims.release(entry.node, self)

    def _entry_resolved(self, entry):
        with self._lock:
            self._waits.pop(id(entry.node), None)
            self._release_claim(entry)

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
        with self._lock:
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
            resolved.add_done_callback(lambda _outcome, e=entry: self._entry_resolved(e))
            try:
                dependencies = tuple(node.dependencies)
                for dep in dependencies:
                    if isinstance(dep, RecursiveFuture):
                        dep_entry = self._ensure_entry(dep)
                        entry.dep_sources.append((dep, dep_entry))
                    elif isinstance(dep, concurrent.futures.Future):
                        plain = self._ensure_plain(dep)
                        entry.dep_sources.append((dep, plain))
            except BaseException:
                if not is_root and not entry.resolved.done():
                    entry.resolved.force_cancel()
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
                outcome.add_done_callback(
                    lambda _outcome, e=entry: self._on_dependency_done(e)
                )
            self._activate_entry(entry)
            return entry

    def _on_dependency_done(self, entry):
        with self._lock:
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
            if outcome.cancelled() or outcome.exception() is not None:
                self._cancel_entry(entry, getattr(source, "origin", None))
                return

        if not self.force and entry.node._outcome_is_current():
            with entry.node._lock:
                raw = entry.node._outcome
                generation = entry.node._generation
                origin = entry.node._failure_origin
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
        raw.add_done_callback(lambda _outcome, e=entry: self._on_raw_done(e))
        self.pool._submit_worker(self, entry)

    def _worker_start(self, entry):
        with self._lock:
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
            entry.raw.set_exception(exc)
            entry.node._record_failure(entry.raw, entry.generation, exc)
            execution.finish_lifecycle(exc)
            return
        run_attempts(entry.node, execution, entry.raw, entry.generation, args, kwargs)

    # ------------------------------------------------------------ #
    # Raw outcome and resolution
    # ------------------------------------------------------------ #
    def _on_raw_done(self, entry):
        with self._lock:
            if entry.state == "settled":
                return
            entry.state = "settled"
            entry.execution_started = True
            if self._closed or self._cancelled or self._rejected:
                if not entry.resolved.done():
                    entry.resolved.force_cancel()
                self._release_claim(entry)
                return
            self._resolve_raw_entry(entry)

    def _resolve_raw_entry(self, entry):
        raw = entry.raw
        if raw is None:
            entry.resolved.force_cancel()
            return
        if raw.cancelled():
            entry.origin = entry.origin if entry.origin is not None else entry.node.failure_origin
            entry.resolved.force_cancel()
            self._entry_resolved(entry)
            return
        try:
            exc = raw.exception()
            if exc is not None:
                entry.origin = FailureOrigin(entry.node, exc)
                entry.resolved.set_exception(exc)
                self._entry_resolved(entry)
                return
            value = raw.result()
        except BaseException as exc:
            exc = normalise_exception(exc)
            entry.origin = FailureOrigin(entry.node, exc)
            entry.resolved.set_exception(exc)
            self._entry_resolved(entry)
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
        entry.node._settle_cancelled(outcome, generation, origin)
        entry.state = "settled"
        entry.resolved.force_cancel()
        self._entry_resolved(entry)

    def _resolve_value(self, entry, value, visited):
        if entry.resolved.done():
            self._entry_resolved(entry)
            return
        if isinstance(value, RecursiveFuture):
            self._follow_returned_node(entry, value)
            return
        if isinstance(value, concurrent.futures.Future):
            self._follow_returned_plain(entry, value, visited)
            return
        entry.resolved.set_result(value)
        self._entry_resolved(entry)

    def _follow_returned_node(self, entry, target_node):
        try:
            target = self._ensure_entry(target_node)
        except BusyStepError as exc:
            self._reject(exc)
            return
        except BaseException as exc:
            self._fail(normalise_exception(exc))
            return
        if self._closed or self._cancelled or self._rejected:
            if not entry.resolved.done():
                entry.resolved.force_cancel()
            self._release_claim(entry)
            return
        if not self._add_wait(entry, target):
            entry.origin = None
            entry.resolved.set_exception(CycleError("dependency cycle detected"))
            self._entry_resolved(entry)
            return
        if target.resolved.done():
            self._remove_wait(entry, target)
            self._propagate_resolution(entry, target)
            return
        target.resolved.add_done_callback(
            lambda _outcome, e=entry, t=target: self._on_target_resolved(e, t)
        )

    def _on_target_resolved(self, entry, target):
        with self._lock:
            self._remove_wait(entry, target)
            if entry.resolved.done():
                return
            if self._closed or self._cancelled or self._rejected:
                entry.resolved.force_cancel()
                self._entry_resolved(entry)
                return
            self._propagate_resolution(entry, target)

    def _propagate_resolution(self, entry, target):
        outcome = target.resolved
        if outcome.cancelled():
            entry.origin = getattr(target, "origin", None)
            entry.resolved.force_cancel()
            self._entry_resolved(entry)
            return
        try:
            exc = outcome.exception()
        except BaseException as err:
            entry.origin = getattr(target, "origin", None)
            entry.resolved.set_exception(normalise_exception(err))
            self._entry_resolved(entry)
            return
        if exc is not None:
            entry.origin = getattr(target, "origin", None)
            entry.resolved.set_exception(exc)
            self._entry_resolved(entry)
            return
        value = outcome.result()
        self._resolve_value(entry, value, {id(entry.node), id(target.node)})

    def _follow_returned_plain(self, entry, future, visited):
        key = id(future)
        if key in visited:
            entry.origin = None
            entry.resolved.set_exception(CycleError("dependency cycle detected"))
            self._entry_resolved(entry)
            return
        next_visited = visited | {key}

        def on_done(_completed):
            with self._lock:
                if entry.resolved.done():
                    return
                if self._closed or self._cancelled or self._rejected:
                    entry.resolved.force_cancel()
                    self._entry_resolved(entry)
                    return
                if future.cancelled():
                    entry.origin = None
                    entry.resolved.force_cancel()
                    self._entry_resolved(entry)
                    return
                try:
                    exc = future.exception()
                    if exc is not None:
                        entry.origin = None
                        entry.resolved.set_exception(exc)
                        self._entry_resolved(entry)
                        return
                    value = future.result()
                except BaseException as err:
                    entry.origin = None
                    entry.resolved.set_exception(normalise_exception(err))
                    self._entry_resolved(entry)
                    return
                self._resolve_value(entry, value, next_visited)

        future.add_done_callback(on_done)

    # ------------------------------------------------------------ #
    # Plain future dependencies
    # ------------------------------------------------------------ #
    def _ensure_plain(self, future):
        with self._lock:
            state = self._plain.get(id(future))
            if state is not None and state.root_future is future:
                return state
            state = _PlainResolution(future)
            self._plain[id(future)] = state
        self._follow_plain_chain(future, state.resolved, {id(future)})
        return state

    def _follow_plain_chain(self, future, resolved, visited):
        def on_done(_completed):
            with self._lock:
                if resolved.done():
                    return
                if future.cancelled():
                    resolved.force_cancel()
                    return
                try:
                    exc = future.exception()
                    if exc is not None:
                        resolved.set_exception(exc)
                        return
                    value = future.result()
                except BaseException as err:
                    resolved.set_exception(normalise_exception(err))
                    return
            if isinstance(value, concurrent.futures.Future):
                key = id(value)
                if key in visited:
                    resolved.set_exception(CycleError("dependency cycle detected"))
                    return
                self._follow_plain_chain(value, resolved, visited | {key})
                return
            resolved.set_result(value)

        future.add_done_callback(on_done)


class RecursivePool:
    """Evaluate recursive dependency graphs with a bounded worker pool."""

    @staticmethod
    def _shutdown_live_pools():
        for pool in list(LIVE_POOLS):
            pool.close()

    def __init__(self, max_workers: int | None = 16):
        if max_workers is not None and (
            isinstance(max_workers, bool)
            or not isinstance(max_workers, int)
            or max_workers < 1
        ):
            raise ValueError(
                f"max_workers must be a positive integer or None, got {max_workers!r}"
            )
        self.max_workers = max_workers
        self._executor = None
        self._shutdown = False
        self._entered = False
        self._lock = threading.RLock()
        self._evaluations = weakref.WeakSet()
        LIVE_POOLS.add(self)

    def ensure_executor(self) -> None:
        with self._lock:
            if self._shutdown:
                return
            if self._executor is None:
                self._executor = concurrent.futures.ThreadPoolExecutor(
                    max_workers=self.max_workers, thread_name_prefix="graph-worker"
                )

    def __enter__(self):
        with self._lock:
            if self._entered:
                raise RuntimeError("RecursivePool.__enter__ called more than once")
            self._entered = True
            self._shutdown = False
            self.ensure_executor()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return None

    def close(self) -> None:
        with self._lock:
            if self._shutdown:
                return
            self._shutdown = True
            self._entered = True
            evaluations = list(self._evaluations)
            executor = self._executor
        for evaluation in evaluations:
            evaluation.cancel()
        if executor is not None:
            executor.shutdown(wait=True, cancel_futures=True)
            with self._lock:
                if self._executor is executor:
                    self._executor = None

    def _submit_worker(self, evaluation, entry) -> None:
        self.ensure_executor()
        with self._lock:
            if self._shutdown:
                if not entry.raw.done():
                    entry.raw.force_cancel()
                    entry.node._record_cancelled(
                        entry.raw, entry.generation, None
                    )
                if not entry.resolved.done():
                    entry.resolved.force_cancel()
                return
            executor = self._executor
        if executor is not None:
            executor.submit(evaluation._run_entry, entry)

    def submit(self, graph_future: RecursiveFuture, *, force=False) -> Evaluation:
        """Start an evaluation for ``graph_future`` and return its handle."""
        if not isinstance(graph_future, RecursiveFuture):
            raise TypeError(
                f"graph_future must be a RecursiveFuture, got {type(graph_future).__name__}"
            )
        validate(graph_future)
        evaluation = Evaluation(self, graph_future, force=force)
        self._evaluations.add(evaluation)
        with self._lock:
            if self._shutdown:
                evaluation._result.force_cancel()
                return evaluation
        evaluation._start()
        return evaluation

    def result(self, graph_future: RecursiveFuture, timeout=None, *, force=False):
        return self.submit(graph_future, force=force).result(timeout=timeout)


atexit.register(RecursivePool._shutdown_live_pools)
