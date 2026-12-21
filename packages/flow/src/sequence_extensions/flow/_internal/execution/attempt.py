"""Attempt state, unwrap helpers, and node-record assembly shared by run paths."""

from __future__ import annotations

import threading
import time

from sequence_extensions.flow._internal.normalise import normalise_exception

from ..config.context import Context
from ..node_policy import NodePolicy
from ..occurrences import occurrence_of
from ..params import Params
from ..recording.attempts import AttemptRecording
from ..recording.records import Records
from .gather import Gather
from .outcome import ChildResult, PartialResult


class AttemptState:
    __slots__ = (
        "attempt",
        "started",
        "clock",
        "ended",
        "clock_end",
        "worker",
        "args",
        "kwargs",
        "raw_result",
        "returned",
    )

    def __init__(self, attempt, args, kwargs):
        self.attempt = attempt
        self.started = Records.utcnow()
        self.clock = time.perf_counter()
        self.ended = None
        self.clock_end = None
        self.worker = threading.current_thread().name
        self.args = args
        self.kwargs = kwargs
        self.raw_result = None
        self.returned = None

    def mark_ended(self):
        self.ended = Records.utcnow()
        self.clock_end = time.perf_counter()

    @staticmethod
    def new_state(args, kwargs, states):
        state = AttemptState(len(states) + 1, args, kwargs)
        states.append(state)
        return state


class AttemptExecution:
    """Run a node body and unwrap dependency results for an attempt."""

    @staticmethod
    def deadlock_guard(future):
        if Context.in_node_body() and not future.done():
            raise RuntimeError(
                "blocked on an incomplete future inside a node body; return the future "
                "instead (or submit a dependent node)"
            )

    @staticmethod
    def run_body(ctx, node, state, args, kwargs, *, process_worker, before=None):
        node._runtime_param_values = Params.runtime_args_map(node, args, kwargs)
        try:
            with Context.frame_scope():
                if ctx is not None:
                    with Context.execution_scope(
                        ctx=ctx,
                        path=node.path,
                        node=node,
                        attempt=state.attempt,
                        process_worker=process_worker,
                        in_body=True,
                    ):
                        if before is not None:
                            before()
                        result = node._function.fn(*args, **kwargs)
                else:
                    if before is not None:
                        before()
                    result = node._function.fn(*args, **kwargs)
        except BaseException:
            state.mark_ended()
            raise
        state.mark_ended()
        state.raw_result = result
        return result

    @staticmethod
    def _unwrap_value(value):
        while isinstance(value, (ChildResult, PartialResult)):
            value = value.value
        return value

    @staticmethod
    def unwrap_args(args, kwargs):
        return (
            tuple(AttemptExecution._unwrap_value(a) for a in args),
            {k: AttemptExecution._unwrap_value(v) for k, v in kwargs.items()},
        )

    @staticmethod
    def collect_unwrapped(template, *values):
        return Gather.fill(template, tuple(ChildResult.unwrap(v) for v in values))


class AttemptRecords:
    """Assemble attempt records and dependency identities for the log."""

    @staticmethod
    def dependency_identities_for_log(node):
        found = []
        seen = set()

        def visit(dep):
            occurrence = occurrence_of(dep)
            if occurrence is None:
                return
            marker = id(occurrence)
            if marker in seen:
                return
            seen.add(marker)
            if occurrence._kind == "gather":
                for child in occurrence.argument_deps():
                    visit(child)
                return
            found.append(occurrence)

        for dep in node.argument_deps():
            visit(dep)
        unique = {(tuple(d.path), d.instance): d for d in found}
        return tuple(unique[key] for key in sorted(unique))

    @staticmethod
    def patch_child_record(record, node, attempt):
        out = dict(record)
        out["attempt"] = attempt
        if out.get("record") == "node":
            path = tuple(out.get("path") or ())
            if path[: len(node.path)] == node.path and out.get("parent_attempt") == 1:
                out["parent_attempt"] = attempt
            elif out.get("node") == node.name and path == node.path:
                out["parent_attempt"] = node._parent_attempt
        return out

    @staticmethod
    def make_node_record(
        ctx,
        node,
        *,
        attempt,
        status,
        value,
        error,
        started,
        ended,
        duration_ms,
        worker,
        args,
        kwargs,
    ):
        policy, sources = NodePolicy.effective(node)
        summary = bool(ctx.runlog is not None and getattr(ctx.runlog, "summary", False))
        return AttemptRecording.attempt_record(
            run_id=ctx.run_id,
            node=node.name,
            path=node.path,
            instance=node.instance,
            attempt=attempt,
            parent_attempt=node._parent_attempt,
            status=status,
            policy=policy,
            policy_sources=sources,
            dependencies=AttemptRecords.dependency_identities_for_log(node),
            args=args,
            kwargs=kwargs,
            started=started,
            ended=ended,
            duration_ms=duration_ms,
            worker=worker,
            value=value,
            error=error,
            summary=summary,
        )

    @staticmethod
    def node_attempt_record(
        ctx,
        node,
        *,
        state,
        attempt,
        status,
        error,
        duration,
        fallback_args=(),
        fallback_kwargs=None,
    ):
        if state is not None:
            started = state.started
            worker = state.worker
            args = state.args
            kwargs = state.kwargs
            ended = state.ended if status in ("ok", "error") else None
            ended = ended or Records.utcnow()
        else:
            started = ended = Records.utcnow()
            worker = threading.current_thread().name
            args = fallback_args
            kwargs = fallback_kwargs or {}
        if status == "ok":
            rec_status, rec_error = "ok", None
            value = state.raw_result if state is not None else None
        elif status == "error":
            rec_status, rec_error, value = "error", normalise_exception(error), None
        elif status == "timeout":
            rec_status = "timeout"
            rec_error = (
                normalise_exception(error)
                if error is not None
                else TimeoutError(f"attempt {attempt} exceeded timeout")
            )
            value = None
        else:
            rec_status, rec_error, value = "cancelled", None, None
        return AttemptRecords.make_node_record(
            ctx,
            node,
            attempt=attempt,
            status=rec_status,
            value=value,
            error=rec_error,
            started=started,
            ended=ended,
            duration_ms=int(duration * 1000),
            worker=worker,
            args=args,
            kwargs=kwargs,
        )

    @staticmethod
    def pending_node_record(ctx, node, state, *, status, value, error, ended, duration_ms):
        return AttemptRecords.make_node_record(
            ctx,
            node,
            attempt=state.attempt,
            status=status,
            value=value,
            error=error,
            started=state.started,
            ended=ended,
            duration_ms=duration_ms,
            worker=state.worker,
            args=state.args,
            kwargs=state.kwargs,
        )
