"""Direct (plain-call) node execution, synchronous in the caller thread."""

from __future__ import annotations

from sequence_extensions.futures import GraphFuture

from .._config.context import current_context, current_node_attempt, current_node_path
from .._graph import FlowNode
from .._params import _build_param_specs, _declared_policy
from .attempt import (
    _deadlock_guard,
    _new_state,
    _node_attempt_record,
    _run_body,
    _unwrap_args,
)


def _run_direct_node(nf, args, kwargs):
    ctx = current_context()
    if ctx is not None:
        path = current_node_path() + (nf.name,)
        parent_attempt = current_node_attempt()
    else:
        path = (nf.name,)
        parent_attempt = None
    specs, layout, _bound = _build_param_specs(nf, args, kwargs)
    if ctx is not None:
        for spec in specs:
            spec.settable = False
            spec.read_only = True
    direct_node = FlowNode(
        ctx.graph if ctx is not None else None,
        name=nf.name,
        path=path,
        instance=1,
        kind="node",
        function=nf,
        specs=specs,
        args=args,
        kwargs=kwargs,
        layout=layout,
        auto_resolve=False,
        declared_policy=_declared_policy(nf),
    )
    direct_node._parent_attempt = parent_attempt
    values, _sources = direct_node._effective_policy()
    timeout = values["timeout"]
    retries = int(values["retries"])
    delay = float(values["retry_delay_seconds"])
    pass_ = ctx.pass_obj if ctx is not None else None

    def resolve_value(value):
        if isinstance(value, FlowNode):
            if pass_ is not None and ctx.mode == "run":
                return pass_.resolve_dependency(value)
            if value._has_value:
                return value._value
        return value

    call_args = [resolve_value(value) for value in args]
    call_kwargs = {key: resolve_value(value) for key, value in kwargs.items()}
    states = []

    def body(*a, **k):
        a, k = _unwrap_args(a, k)
        state = _new_state(a, k, states)
        return _run_body(
            ctx,
            direct_node,
            state,
            a,
            k,
            process_worker=ctx is not None and ctx.mode == "process_child",
        )

    def log_direct(attempt, status, error, duration):
        if ctx is None or ctx.mode not in ("run", "process_child"):
            return
        state = states[attempt - 1] if attempt - 1 < len(states) else None
        record = _node_attempt_record(
            ctx,
            direct_node,
            state=state,
            attempt=attempt,
            status=status,
            error=error,
            duration=duration,
        )
        if ctx.mode == "run" and pass_ is not None:
            pass_.add_record(direct_node, record)
        elif ctx.mode == "process_child" and ctx.runlog is not None:
            ctx.runlog.write(record)

    future = GraphFuture(
        body,
        *call_args,
        process=False,
        timeout=timeout,
        retries=retries,
        retry_delay=delay,
        on_attempt=log_direct,
        guard=_deadlock_guard,
        **call_kwargs,
    )
    future._run()
    return future.future.result()
