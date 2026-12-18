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
        self.session = None

    def __repr__(self):
        return f"<FlowContext {self.run_id!r} mode={self.mode!r}>"


@dataclass(frozen=True)
class ContextState:
    run: FlowContext | None = None
    node_path: tuple = ()
    node: object = None
    node_attempt: int | None = None
    in_process_worker: bool = False
    in_node_body: bool = False


EMPTY = ContextState()
_context: contextvars.ContextVar = contextvars.ContextVar(
    "sequence_extensions_flow_context", default=None
)
MISSING = object()
frames_var = contextvars.ContextVar("sequence_extensions_flow_frames", default=())


class Context:
    """The ambient execution context: state accessors and scope managers."""

    @staticmethod
    def state() -> ContextState:
        st = _context.get()
        return st if st is not None else EMPTY

    @staticmethod
    def _replace(**fields):
        return _context.set(dataclasses.replace(Context.state(), **fields))

    @staticmethod
    def current_context():
        return Context.state().run

    @staticmethod
    def current_node_path():
        return Context.state().node_path

    @staticmethod
    def current_node():
        return Context.state().node

    @staticmethod
    def current_node_attempt():
        return Context.state().node_attempt

    @staticmethod
    def in_process_worker():
        return Context.state().in_process_worker

    @staticmethod
    def in_node_body():
        return Context.state().in_node_body

    @staticmethod
    def current_frame():
        frames = frames_var.get()
        return frames[-1] if frames else None

    @staticmethod
    @contextmanager
    def frame_scope():
        token = frames_var.set(frames_var.get() + ({},))
        try:
            yield frames_var.get()[-1]
        finally:
            frames_var.reset(token)

    @staticmethod
    @contextmanager
    def execution_scope(
        *,
        ctx=MISSING,
        path=MISSING,
        node=MISSING,
        attempt=MISSING,
        process_worker=MISSING,
        in_body=MISSING,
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
            if value is not MISSING:
                provided[field] = coerce(value) if coerce else value
        tok = Context._replace(**provided) if provided else None
        try:
            yield
        finally:
            if tok is not None:
                _context.reset(tok)
