"""Direct (plain-call) node execution, synchronous in the caller thread."""

from __future__ import annotations

import concurrent.futures

from sequence_extensions.futures import RecursiveFuture

from ..config.context import Context
from ..graph import FlowNode
from ..node_policy import NodePolicy
from ..params import Params
from .attempt import AttemptExecution, AttemptRecords, AttemptState


class Direct:
    """Synchronous plain-call node execution in the caller thread."""

    @staticmethod
    def run_direct_node(nf, args, kwargs):
        ctx = Context.current_context()
        if ctx is not None:
            path = Context.current_node_path() + (nf.name,)
            parent_attempt = Context.current_node_attempt()
        else:
            path = (nf.name,)
            parent_attempt = None
        specs, layout, _bound = Params.build_param_specs(nf, args, kwargs)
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
            declared_policy=Params._declared_policy(nf),
        )
        direct_node._parent_attempt = parent_attempt
        values, _sources = NodePolicy.effective(direct_node)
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
            a, k = AttemptExecution.unwrap_args(a, k)
            state = AttemptState.new_state(a, k, states)
            return AttemptExecution.run_body(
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
            record = AttemptRecords.node_attempt_record(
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

        future = RecursiveFuture(
            body,
            *call_args,
            process=False,
            timeout=timeout,
            retries=retries,
            retry_delay=delay,
            on_attempt=log_direct,
            guard=AttemptExecution.deadlock_guard,
            **call_kwargs,
        )
        result = future.run()
        seen = set()
        while isinstance(result, (RecursiveFuture, concurrent.futures.Future)):
            marker = id(result)
            if marker in seen:
                raise RuntimeError("a node returned a cyclic future")
            seen.add(marker)
            result = result.result()
        return result
