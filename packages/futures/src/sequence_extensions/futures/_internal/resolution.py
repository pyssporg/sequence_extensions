"""Resolution state machine for raw outcomes, returned work, and plain futures."""

import concurrent.futures

from .core import FailureOrigin, FutureBase
from .errors import BusyStepError, CycleError
from .outcome import Outcome, normalise_exception
from .wait_graph import WaitGraph


class PlainResolution:
    """Evaluation-local resolution state for an external plain future."""

    def __init__(self, root_future):
        self.root_future = root_future
        self.resolved = Outcome()


class _Read:
    __slots__ = ("kind", "value", "error")

    def __init__(self, kind, value=None, error=None):
        self.kind = kind
        self.value = value
        self.error = error


def read_future(future) -> _Read:
    """Read one done Outcome or plain future into one consistent result shape."""
    if future.cancelled():
        return _Read("cancelled")
    try:
        exc = future.exception()
        if exc is not None:
            return _Read("error", error=exc)
        return _Read("value", value=future.result())
    except BaseException as exc:
        return _Read("error", error=normalise_exception(exc))


class Resolver:
    """Resolve entries and plain futures for exactly one evaluation."""

    def __init__(self, evaluation):
        self._eval = evaluation
        self._waits = WaitGraph()
        self._plain = {}

    # ------------------------------------------------------------ #
    # Combined declared-dependency / returned-work wait graph
    # ------------------------------------------------------------ #
    def add_dependency(self, entry, dependency_entry) -> None:
        self._waits.add_or_raise(entry.node, dependency_entry.node)

    def satisfy_dependencies(self, entry) -> None:
        self._waits.drop_outgoing(entry.node)

    def drop_entry(self, entry) -> None:
        self._waits.drop(entry.node)

    # ------------------------------------------------------------ #
    # Entry resolution
    # ------------------------------------------------------------ #
    def _commit_result(self, entry, value) -> None:
        self._eval._commit_result_locked(entry.resolved, value)
        self._eval._entry_resolved_locked(entry)

    def _cancel(self, entry, origin) -> None:
        entry.origin = origin
        self._eval._commit_cancel_locked(entry.resolved)
        self._eval._entry_resolved_locked(entry)

    def _fail(self, entry, error, origin) -> None:
        entry.origin = origin
        self._eval._commit_exception_locked(entry.resolved, error)
        self._eval._entry_resolved_locked(entry)

    def resolve_raw(self, entry) -> None:
        raw = entry.raw
        if raw is None:
            self._cancel(entry, entry.origin)
            return
        seen = read_future(raw)
        if seen.kind == "cancelled":
            origin = entry.origin
            if origin is None:
                origin = entry.node.failure_origin
            self._cancel(entry, origin)
            return
        if seen.kind == "error":
            self._fail(entry, seen.error, FailureOrigin(entry.node, seen.error))
            return
        entry.origin = None
        self.resolve_value(entry, seen.value, {id(entry.node)})

    def resolve_value(self, entry, value, visited) -> None:
        if entry.resolved.done():
            self._eval._entry_resolved_locked(entry)
            return
        if isinstance(value, FutureBase):
            self._follow_node(entry, value)
            return
        if isinstance(value, concurrent.futures.Future):
            self._watch_plain(value, entry.resolved, visited, entry=entry)
            return
        self._commit_result(entry, value)

    def _follow_node(self, entry, target_node) -> None:
        evaluation = self._eval
        try:
            target = evaluation._ensure_entry(target_node)
        except BusyStepError as exc:
            evaluation._reject(exc)
            evaluation._commit_cancel_locked(entry.resolved)
            evaluation._entry_resolved_locked(entry)
            return
        except CycleError as exc:
            self._fail(entry, exc, None)
            return
        except BaseException as exc:
            evaluation._fail(normalise_exception(exc))
            evaluation._commit_cancel_locked(entry.resolved)
            evaluation._entry_resolved_locked(entry)
            return
        if entry.resolved.done():
            evaluation._entry_resolved_locked(entry)
            return
        if evaluation._closed or evaluation._cancelled or evaluation._rejected:
            evaluation._commit_cancel_locked(entry.resolved)
            evaluation._entry_resolved_locked(entry)
            return
        if not self._waits.add(entry.node, target.node):
            self._fail(entry, CycleError("dependency cycle detected"), None)
            return
        if target.resolved.done():
            self._waits.remove(entry.node, target.node)
            self.propagate(entry, target)
            return
        target.resolved._add_internal_callback(
            lambda _outcome, e=entry, t=target: self.on_target_resolved(e, t)
        )

    def on_target_resolved(self, entry, target) -> None:
        evaluation = self._eval
        with evaluation._locked():
            self._waits.remove(entry.node, target.node)
            if entry.resolved.done():
                return
            if evaluation._closed or evaluation._cancelled or evaluation._rejected:
                evaluation._commit_cancel_locked(entry.resolved)
                evaluation._entry_resolved_locked(entry)
                return
            self.propagate(entry, target)

    def propagate(self, entry, target) -> None:
        seen = read_future(target.resolved)
        origin = getattr(target, "origin", None)
        if seen.kind == "cancelled":
            self._cancel(entry, origin)
        elif seen.kind == "error":
            self._fail(entry, seen.error, origin)
        else:
            self.resolve_value(entry, seen.value, {id(entry.node), id(target.node)})

    def _watch_plain(self, future, resolved, visited, *, entry=None) -> None:
        """One completion policy for returned plain futures and dependency chains."""
        if entry is not None:
            key = id(future)
            if key in visited:
                self._fail(entry, CycleError("dependency cycle detected"), None)
                return
            next_visited = visited | {key}
        else:
            next_visited = visited

        def on_done(_completed):
            evaluation = self._eval
            with evaluation._locked():
                if resolved.done():
                    return
                if entry is not None and (
                    evaluation._closed
                    or evaluation._cancelled
                    or evaluation._rejected
                ):
                    evaluation._commit_cancel_locked(resolved)
                    evaluation._entry_resolved_locked(entry)
                    return
                seen = read_future(future)
                if seen.kind == "cancelled":
                    if entry is not None:
                        self._cancel(entry, None)
                    else:
                        evaluation._commit_cancel_locked(resolved)
                    return
                if seen.kind == "error":
                    if entry is not None:
                        self._fail(entry, seen.error, None)
                    else:
                        evaluation._commit_exception_locked(resolved, seen.error)
                    return
                value = seen.value
                if entry is not None:
                    self.resolve_value(entry, value, next_visited)
                    return
                if isinstance(value, concurrent.futures.Future):
                    key = id(value)
                    if key in visited:
                        evaluation._commit_exception_locked(
                            resolved, CycleError("dependency cycle detected")
                        )
                        return
                    self._watch_plain(value, resolved, visited | {key})
                    return
                evaluation._commit_result_locked(resolved, value)

        future.add_done_callback(on_done)

    # ------------------------------------------------------------ #
    # Dependency cancellation/failure when a step never runs
    # ------------------------------------------------------------ #
    def cancel_entry(self, entry, origin) -> None:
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
            self._eval._deliveries.append(committed)
        self._eval._commit_cancel_locked(entry.resolved)
        self._eval._entry_resolved_locked(entry)

    def fail_entry(self, entry, error, origin) -> None:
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
            self._eval._deliveries.append(committed)
        self._eval._commit_exception_locked(entry.resolved, error)
        self._eval._entry_resolved_locked(entry)

    # ------------------------------------------------------------ #
    # Plain future dependencies and returned plain chains
    # ------------------------------------------------------------ #
    def ensure_plain(self, future):
        evaluation = self._eval
        with evaluation._locked():
            state = self._plain.get(id(future))
            if state is not None and state.root_future is future:
                return state
            state = PlainResolution(future)
            self._plain[id(future)] = state
        self._watch_plain(future, state.resolved, {id(future)})
        return state
