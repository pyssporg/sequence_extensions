"""Execution context shared by the graph, executor, node decorator and gather."""

from __future__ import annotations

import contextvars
import dataclasses
import threading
from contextlib import contextmanager
from dataclasses import dataclass


class FlowContext:
    """One construct, resolve, or run operation over a graph."""

    def __init__(
        self,
        *,
        run_id=None,
        node_name=None,
        graph=None,
        runlog=None,
        executor=None,
        mode="construct",
    ):
        self.run_id = run_id
        self.node_name = node_name
        self.graph = graph
        self.runlog = runlog
        self.executor = executor
        self.mode = mode
        self.cancelled = threading.Event()
        self.frames: list[dict] = []
        self.pass_obj = None

    def __repr__(self):
        return f"<FlowContext {self.run_id!r} mode={self.mode!r}>"


@dataclass(frozen=True)
class _ContextState:
    run: FlowContext | None = None
    node_path: tuple = ()
    node: object = None
    node_attempt: int | None = None
    in_process_worker: bool = False
    in_node_body: bool = False


_EMPTY = _ContextState()
_context: contextvars.ContextVar = contextvars.ContextVar(
    "sequence_extensions_flow_context", default=None
)


def _state() -> _ContextState:
    st = _context.get()
    return st if st is not None else _EMPTY


def _replace(**fields):
    return _context.set(dataclasses.replace(_state(), **fields))


def current_context():
    return _state().run


def current_node_path():
    return _state().node_path


def current_node():
    return _state().node


def current_node_attempt():
    return _state().node_attempt


def in_process_worker():
    return _state().in_process_worker


def in_node_body():
    return _state().in_node_body


_MISSING = object()

_frames_var = contextvars.ContextVar("sequence_extensions_flow_frames", default=())


def current_frame():
    frames = _frames_var.get()
    return frames[-1] if frames else None


@contextmanager
def frame_scope():
    token = _frames_var.set(_frames_var.get() + ({},))
    try:
        yield _frames_var.get()[-1]
    finally:
        _frames_var.reset(token)


@contextmanager
def execution_scope(
    *,
    ctx=_MISSING,
    path=_MISSING,
    node=_MISSING,
    attempt=_MISSING,
    process_worker=_MISSING,
    in_body=_MISSING,
):
    provided = {}
    for field, value, coerce in (
        ("run", ctx, None),
        ("node_path", path, tuple),
        ("node", node, None),
        ("node_attempt", attempt, None),
        ("in_process_worker", process_worker, bool),
        ("in_node_body", in_body, bool),
    ):
        if value is not _MISSING:
            provided[field] = coerce(value) if coerce else value
    tok = _replace(**provided) if provided else None
    try:
        yield
    finally:
        if tok is not None:
            _context.reset(tok)
