"""Process-child entry, record replay transport, and child-side execution."""

from __future__ import annotations

import multiprocessing
import threading
import time
from dataclasses import dataclass

from sequence_extensions.futures import normalise_exception

from .._config.context import FlowContext, execution_scope
from .._recording.attempts import attempt_record
from .._recording.records import utcnow


class _RecordBuffer:
    def __init__(self, summary: bool):
        self.summary = bool(summary)
        self.records: list[dict] = []

    def write(self, record: dict) -> None:
        self.records.append(record)


class _Identity:
    __slots__ = ("name", "path", "instance")

    def __init__(self, name, path, instance):
        self.name = name
        self.path = tuple(path)
        self.instance = int(instance)


def _unwrap_child_result(value):
    while isinstance(value, _ChildResult):
        value = value.value
    return value


@dataclass
class _ChildResult:
    value: object
    records: list
    draft: dict

    def __reduce__(self):
        return (_ChildResult, (self.value, self.records, self.draft))


class _ChildFailure(Exception):
    def __init__(self, error, records, draft):
        super().__init__(str(error))
        self.error = error
        self.records = records
        self.draft = draft

    def __reduce__(self):
        return (_ChildFailure, (self.error, self.records, self.draft))


def _run_child_attempt(header, *args, **kwargs):
    """Picklable target run inside a fresh child for exactly one attempt."""
    threading.current_thread().name = f"proc-{multiprocessing.current_process().name}"
    node_fn = header["node_fn"]
    args = tuple(_unwrap_child_result(arg) for arg in args)
    kwargs = {key: _unwrap_child_result(value) for key, value in kwargs.items()}
    path = tuple(header["path"])
    sink = _RecordBuffer(header.get("summary", False))
    ctx = FlowContext(
        run_id=header["run_id"],
        node_name=header.get("run_name"),
        graph=None,
        runlog=sink,
        mode="process_child",
    )
    started_clock = time.perf_counter()
    started = utcnow()
    error = None
    value = None
    deps = tuple(
        _Identity(item["name"], item["path"], item["instance"])
        if isinstance(item, dict)
        else _Identity(*item)
        for item in header.get("dependencies", ())
    )
    policy = header["policy"]
    policy_sources = header["policy_sources"]

    def _record(status, record_error=None, record_value=None):
        return attempt_record(
            run_id=header["run_id"],
            node=header["name"],
            path=path,
            instance=header["instance"],
            attempt=header.get("attempt", 0),
            parent_attempt=header.get("parent_attempt"),
            status=status,
            policy=policy,
            policy_sources=policy_sources,
            dependencies=deps,
            args=args,
            kwargs=kwargs,
            started=started,
            ended=utcnow(),
            duration_ms=int((time.perf_counter() - started_clock) * 1000),
            worker=threading.current_thread().name,
            value=record_value,
            error=record_error,
            summary=header.get("summary", False),
        )

    try:
        with execution_scope(
            ctx=ctx,
            path=path,
            node=None,
            attempt=1,
            process_worker=True,
            in_body=True,
        ):
            try:
                value = node_fn.fn(*args, **kwargs)
            except BaseException as exc:
                error = normalise_exception(exc)
        if error is not None:
            draft = _record("error", record_error=error)
            raise _ChildFailure(error=error, records=sink.records, draft=draft)
        from .gather import _contains_dependency

        if _contains_dependency(value):
            error = RuntimeError("a process worker cannot return a live future")
            draft = _record("error", record_error=error)
            raise _ChildFailure(error=error, records=sink.records, draft=draft)
        draft = _record("ok", record_value=value)
        return _ChildResult(value=value, records=sink.records, draft=draft)
    except _ChildFailure:
        raise
    except BaseException as exc:
        normalised = normalise_exception(exc)
        draft = _record("error", record_error=normalised)
        raise _ChildFailure(error=normalised, records=sink.records, draft=draft) from None
