"""Node-owned persistent RecursiveFuture construction, syncing, and process headers."""

from __future__ import annotations

from sequence_extensions.futures import RecursiveFuture

from ..config.context import Context
from ..node_policy import NodePolicy
from ..occurrences import occurrence_of, register_occurrence
from .attempt import AttemptExecution
from .process import ProcessBody


def _arg_key(value):
    try:
        hash(value)
    except TypeError:
        return id(value)
    return value


class NodeFuture:
    """Build and synchronize a node occurrence's one persistent future."""

    @staticmethod
    def creation_process(node) -> bool:
        if node._kind == "gather":
            return False
        if node.graph is None or node.graph._root is node:
            return False
        ctx = Context.current_context()
        if ctx is None or ctx.executor is None:
            return False
        return getattr(ctx.executor, "process_workers", None) is not None

    @staticmethod
    def function(node, *, process):
        if node._kind == "gather":
            return AttemptExecution.collect_unwrapped, (), {}
        raw_args = node._call_args
        raw_kwargs = node._call_kwargs
        if process:
            header = NodeFuture.process_header(node)
            body = ProcessBody(node._function, header)
            node._process_body = body
            return body, raw_args, raw_kwargs
        node._process_body = None
        return node._future_body_function(), raw_args, raw_kwargs

    @staticmethod
    def process_header(node):
        return {
            "node_fn": node._function,
            "run_id": "",
            "run_name": None,
            "summary": False,
            "name": node.name,
            "path": list(node.path),
            "instance": node.instance,
            "parent_attempt": node._parent_attempt,
            "policy": {},
            "policy_sources": {},
            "dependencies": [],
        }

    @staticmethod
    def update_process_header(node, ctx=None):
        body = node._process_body
        if body is None:
            return
        policy, sources = NodePolicy.effective(node)
        header = body.header
        header["node_fn"] = node._function
        if ctx is not None:
            header["run_id"] = ctx.run_id
            header["run_name"] = ctx.node_name
            header["summary"] = bool(ctx.runlog is not None and ctx.runlog.summary)
        header["name"] = node.name
        header["path"] = list(node.path)
        header["instance"] = node.instance
        header["parent_attempt"] = node._parent_attempt
        header["policy"] = {
            "retries": int(policy["retries"]),
            "retry_delay_seconds": float(policy["retry_delay_seconds"]),
            "timeout": None if policy["timeout"] is None else float(policy["timeout"]),
            "save_payloads": bool(policy["save_payloads"]),
        }
        header["policy_sources"] = dict(sources)
        from .attempt import AttemptRecords

        header["dependencies"] = [
            {"name": d.name, "path": list(d.path), "instance": d.instance}
            for d in AttemptRecords.dependency_identities_for_log(node)
        ]

    @staticmethod
    def build(node, *, process=False, args=None, kwargs=None):
        policy, _sources = NodePolicy.effective(node)
        function, default_args, default_kwargs = NodeFuture.function(node, process=process)
        if node._kind == "gather":
            default_args = NodeFuture.gather_args(node)
            process = False
        if args is not None:
            default_args = tuple(args)
        if kwargs is not None:
            default_kwargs = dict(kwargs)
        future = RecursiveFuture(
            function,
            *default_args,
            process=bool(process) and node._kind != "gather",
            timeout=policy["timeout"],
            retries=int(policy["retries"]),
            retry_delay=float(policy["retry_delay_seconds"]),
            on_attempt=node._record_future_attempt,
            on_resolved=node._record_future_resolved,
            guard=AttemptExecution.deadlock_guard,
            **default_kwargs,
        )
        future.set_name(node.name)
        node._future = future
        node._future_process = bool(process) and node._kind != "gather"
        node._synced_arguments = NodeFuture.arguments_signature(node, bool(process))
        register_occurrence(future, node)
        return future

    @staticmethod
    def gather_args(node):
        args = [node._gather_template]
        for dep in node._gather_deps:
            occurrence = occurrence_of(dep)
            args.append(occurrence._future if occurrence is not None else dep)
        return tuple(args)

    @staticmethod
    def arguments_signature(node, process):
        if node._kind == "gather":
            deps = tuple(
                id(occurrence_of(dep)._future) if occurrence_of(dep) is not None else id(dep)
                for dep in node._gather_deps
            )
            return ("gather", id(node._gather_template), deps)
        raw = (
            tuple(_arg_key(arg) for arg in node._call_args),
            tuple((key, _arg_key(value)) for key, value in sorted(node._call_kwargs.items())),
        )
        overrides = tuple(
            (spec.name, _arg_key(spec.value))
            for spec in node._specs
            if spec.dependency is None
            and (spec.overridden or spec.plan_bound)
            and spec.has_value
        )
        return ("node", process, raw, overrides)

    @staticmethod
    def sync(node, ctx=None, *, force=False):
        future = node._future
        if future is None:
            return future
        process = bool(getattr(node, "_future_process", False))
        wanted = NodeFuture.arguments_signature(node, process)
        if force or getattr(node, "_synced_arguments", None) != wanted:
            if node._kind == "gather":
                future.override_arguments(*NodeFuture.gather_args(node))
            else:
                future.override_arguments(*node._call_args, **node._call_kwargs)
                overrides = {
                    spec.name: spec.value
                    for spec in node._specs
                    if spec.dependency is None
                    and (spec.overridden or spec.plan_bound)
                    and spec.has_value
                }
                if overrides:
                    future.override(**overrides)
            node._synced_arguments = wanted
        policy, _sources = NodePolicy.effective(node)
        timeout = None if policy["timeout"] is None else float(policy["timeout"])
        retries = int(policy["retries"])
        delay = float(policy["retry_delay_seconds"])
        current = future.policy
        if (
            current.timeout != timeout
            or current.retries != retries
            or current.retry_delay != delay
        ):
            future.override_policy(timeout=timeout, retries=retries, retry_delay=delay)
        NodeFuture.update_process_header(node, ctx)
        return future
