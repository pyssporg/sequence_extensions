"""Process-child entry, record replay transport, and child-side execution."""

from __future__ import annotations

import inspect
import multiprocessing
import threading
import time

from sequence_extensions.flow._internal.normalise import normalise_exception

from ..config.context import Context, FlowContext
from ..recording.attempts import AttemptRecording
from ..recording.records import Records
from .gather import Gather
from .outcome import ChildFailure, ChildResult


class RecordBuffer:
    def __init__(self, summary: bool):
        self.summary = bool(summary)
        self.records: list[dict] = []

    def write(self, record: dict) -> None:
        self.records.append(record)


class Identity:
    __slots__ = ("name", "path", "instance")

    def __init__(self, name, path, instance):
        self.name = name
        self.path = tuple(path)
        self.instance = int(instance)


class ProcessBody:
    """Picklable process-mode body exposing the original node signature."""

    def __init__(self, node_fn, header):
        self.node_fn = node_fn
        self.header = header

    @property
    def __signature__(self):
        try:
            return inspect.signature(self.node_fn.fn)
        except (TypeError, ValueError):
            raise AttributeError("__signature__") from None

    def __call__(self, *args, **kwargs):
        return ProcessChild.run_child_attempt(self.header, *args, **kwargs)


class ProcessChild:
    """The picklable target run inside a fresh child for one attempt."""

    @staticmethod
    def run_child_attempt(header, *args, **kwargs):
        """Picklable target run inside a fresh child for exactly one attempt."""
        threading.current_thread().name = f"proc-{multiprocessing.current_process().name}"
        node_fn = header["node_fn"]
        args = tuple(ChildResult.unwrap(arg) for arg in args)
        kwargs = {key: ChildResult.unwrap(value) for key, value in kwargs.items()}
        path = tuple(header["path"])
        sink = RecordBuffer(header.get("summary", False))
        ctx = FlowContext(
            run_id=header["run_id"],
            node_name=header.get("run_name"),
            graph=None,
            runlog=sink,
            mode="process_child",
        )
        started_clock = time.perf_counter()
        started = Records.utcnow()
        error = None
        value = None
        deps = tuple(
            Identity(item["name"], item["path"], item["instance"])
            if isinstance(item, dict)
            else Identity(*item)
            for item in header.get("dependencies", ())
        )
        policy = header["policy"]
        policy_sources = header["policy_sources"]

        def _record(status, record_error=None, record_value=None):
            return AttemptRecording.attempt_record(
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
                ended=Records.utcnow(),
                duration_ms=int((time.perf_counter() - started_clock) * 1000),
                worker=threading.current_thread().name,
                value=record_value,
                error=record_error,
                summary=header.get("summary", False),
            )

        try:
            with Context.execution_scope(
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
                raise ChildFailure(error=error, records=sink.records, draft=draft)
            if Gather.contains_dependency(value):
                error = RuntimeError("a process worker cannot return a live future")
                draft = _record("error", record_error=error)
                raise ChildFailure(error=error, records=sink.records, draft=draft)
            draft = _record("ok", record_value=value)
            return ChildResult(value=value, records=sink.records, draft=draft)
        except ChildFailure:
            raise
        except BaseException as exc:
            normalised = normalise_exception(exc)
            draft = _record("error", record_error=normalised)
            raise ChildFailure(error=normalised, records=sink.records, draft=draft) from None


run_child_attempt = ProcessChild.run_child_attempt
