"""FlowExecutor, Run, and the top-level graph operations."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from sequence_extensions.flow._internal.normalise import normalise_exception
from sequence_extensions.futures import RecursivePool, validate

from .config.context import Context, FlowContext
from .config.options import (
    DEFAULT_LOG_DIR,
    DEFAULT_MAX_WORKERS,
    UNSET,
    OptionChecks,
)
from .execution.finalize import Finalize
from .execution.pass_engine import Pass
from .execution.process import ChildResult
from .graph import (
    FlowGraph,
    FlowNode,
    GraphNodes,
    PlanError,
)
from .params import Params
from .planning.binding import PlanBinding
from .planning.document import PlanDocument
from .recording.records import Records
from .recording.runlog import RunLog

try:
    from .version import __version__ as PACKAGE_VERSION
except ImportError:  # pragma: no cover
    PACKAGE_VERSION = "unknown"

RunStatus = Literal["ok", "error", "timeout", "cancelled"]


@dataclass(frozen=True)
class Run:
    result: Any
    run_id: str
    node: str
    status: RunStatus
    log: Path | None
    duration_ms: int
    attempt: int
    started: str
    ended: str
    error: BaseException | None = None
    failed_nodes: tuple[tuple[str, ...], ...] = ()


class FlowExecutor:
    """The flow executor: graph operations, default pool, and run lifecycle."""

    @staticmethod
    def _validated_policy_mapping(policy):
        if not isinstance(policy, dict):
            raise ValueError(f"policy must be a dict, got {policy!r}")
        unknown = set(policy) - {"retries", "retry_delay_seconds", "timeout"}
        if unknown:
            raise ValueError(f"unknown policy key(s) {sorted(unknown)}")
        OptionChecks.validate_node_policy(
            policy.get("retries", UNSET),
            policy.get("retry_delay_seconds", UNSET),
            policy.get("timeout", UNSET),
        )
        return dict(policy)

    def __init__(
        self,
        *,
        pool=None,
        max_workers=DEFAULT_MAX_WORKERS,
        process_workers=None,
        log=DEFAULT_LOG_DIR,
        summary=False,
        fixed_clock=False,
        name=None,
    ):
        if pool is not None:
            if not isinstance(pool, RecursivePool):
                raise ValueError(f"pool must be a RecursivePool or None, got {pool!r}")
            if process_workers is not None:
                raise ValueError("choose either pool= or process_workers=, not both")
        OptionChecks.check_int(max_workers, "max_workers", minimum=1)
        if process_workers is not None:
            OptionChecks.check_int(process_workers, "process_workers", minimum=1)
        if log == "":
            log = None
        if log is not None and not isinstance(log, (str, Path)):
            raise ValueError(f"log must be a directory path, None, or '', got {log!r}")
        OptionChecks.check_bool(summary, "summary")
        OptionChecks.check_bool(fixed_clock, "fixed_clock")
        if name is not None:
            OptionChecks.check_str(name, "name")
        self.pool = pool
        self.max_workers = max_workers
        self.process_workers = process_workers
        self.log = log
        self.summary = summary
        self.fixed_clock = fixed_clock
        self.name = name
        self._owned_pool = None

    # ------------------------------------------------------------ #
    # Context manager
    # ------------------------------------------------------------ #
    def __enter__(self):
        self.ensure_pool()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close_owned_pool()
        return None

    def ensure_pool(self):
        if self.pool is not None:
            return self.pool
        if self._owned_pool is None:
            workers = self.process_workers if self.process_workers is not None else self.max_workers
            self._owned_pool = RecursivePool(max_workers=workers)
        return self._owned_pool

    def close_owned_pool(self):
        if self._owned_pool is not None:
            self._owned_pool.close()
            self._owned_pool = None

    def on_submitted(self, node, ctx):
        if ctx.mode != "run" or ctx.pass_obj is None:
            return
        pass_ = ctx.pass_obj
        future = pass_.ensure_future(node)
        if ctx.cancelled.is_set() or future.cancelled():
            pass_.cancel_node(node)
            return
        pass_.submit(node, self.ensure_pool())

    # ------------------------------------------------------------ #
    # construct
    # ------------------------------------------------------------ #
    def construct(self, node, *args, plan=None, **kwargs):
        if not getattr(node, "is_node_function", False):
            raise TypeError(f"construct() expects a @node function, got {node!r}")
        if Context.current_context() is not None:
            raise RuntimeError(
                "construct() is a top-level operation; a node body composes nodes "
                "by submitting them and returning a future"
            )
        if Context.in_process_worker():
            raise RuntimeError("construct() inside a process worker is not supported")
        if plan is not None:
            if args or kwargs:
                raise ValueError("construct() with plan= gets its root inputs from the plan")
            document = PlanDocument.validate_plan_document(PlanDocument.load_plan_document(plan))
            decoded = PlanDocument.decode_plan(document)
            args, kwargs = PlanBinding.root_inputs_from_plan(node, decoded)
        else:
            decoded = None
        root_specs, layout, _bound = Params.build_root_specs(node, args, kwargs)
        root = FlowNode(
            None,
            name=node.name,
            path=(node.name,),
            instance=1,
            kind="node",
            function=node,
            specs=root_specs,
            args=args,
            kwargs=kwargs,
            layout=layout,
            auto_resolve=bool(getattr(node, "auto_resolve", False)),
            declared_policy=Params._declared_policy(node),
        )
        root._parent_attempt = None
        graph = FlowGraph(root)
        root.graph = graph
        ctx = FlowContext(
            run_id=f"{node.name}-construct",
            node_name=node.name,
            graph=graph,
            executor=self,
            mode="construct",
        )
        if decoded is not None:
            PlanBinding.prepare_plan(graph, node, decoded, root_specs)
        root._runtime_param_values = root.runtime_args_map(args, kwargs)
        result = None
        try:
            with Context.frame_scope():
                with Context.execution_scope(
                    ctx=ctx,
                    path=root.path,
                    node=root,
                    attempt=None,
                    process_worker=False,
                    in_body=True,
                ):
                    result = node.fn(*args, **kwargs)
        except PlanError:
            raise
        except Exception:
            result = None
        refs = []
        GraphNodes.flatten_nodes(result, refs)
        root._return_refs = refs
        FlowExecutor._validate_graph(graph)
        return graph

    @staticmethod
    def _validate_graph(graph):
        validate(graph.nodes, lambda current: current.argument_deps())

    # ------------------------------------------------------------ #
    # resolve / enable_auto_resolve
    # ------------------------------------------------------------ #
    def resolve(self, graph, node=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"resolve() expects a FlowGraph, got {graph!r}")
        FlowExecutor._validate_graph(graph)
        pool = self.ensure_pool()
        ctx = FlowContext(
            run_id=f"{graph._root.name}-resolve",
            node_name=graph._root.name,
            graph=graph,
            executor=self,
            mode="resolve",
        )
        pass_ = Pass(
            ctx,
            graph,
            mode="resolve",
            process_mode=self.process_workers is not None,
        )
        if node is not None:
            target = graph.lookup_target_node(node)
            if not target._has_value or target._needs_rebuild:
                self.resolve_one(target, pass_, pool)
            return
        attempted = set()
        while True:
            candidates = [
                candidate
                for candidate in graph.nodes
                if candidate.auto_resolve
                and candidate not in attempted
                and (not candidate._has_value or candidate._needs_rebuild)
            ]
            if not candidates:
                break
            candidate = candidates[0]
            attempted.add(candidate)
            self.resolve_one(candidate, pass_, pool)

    def resolve_one(self, node, pass_, pool, _resolving=None):
        if _resolving is None:
            _resolving = set()
        if node in _resolving:
            return
        _resolving.add(node)
        try:
            for dep in node.argument_deps():
                if not dep._has_value or dep._needs_rebuild:
                    self.resolve_one(dep, pass_, pool, _resolving)
        finally:
            _resolving.discard(node)
        future = pass_.ensure_future(node)
        if pass_.ctx.cancelled.is_set():
            future.cancel()
            return
        if future.cancelled():
            return
        completion = pass_.submit(node, pool)
        try:
            result = ChildResult.unwrap(completion.result())
        except BaseException as exc:
            node._error = normalise_exception(exc)
            node.clear_value()
            raise
        if node._kind == "gather":
            node.set_value(result, provisional=True)
            return
        resolved, complete, refs = GraphNodes.substitute_refs(result)
        node._return_refs = refs
        if complete:
            node.set_value(resolved, provisional=True)
        else:
            node.clear_value()

    def enable_auto_resolve(self, graph, node):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"enable_auto_resolve() expects a FlowGraph, got {graph!r}")
        target = graph.lookup_target_node(node)
        target.auto_resolve = True
        return target

    # ------------------------------------------------------------ #
    # override / reset_overrides
    # ------------------------------------------------------------ #
    def override(self, graph, node, *, params=None, policy=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"override() expects a FlowGraph, got {graph!r}")
        target = graph.lookup_target_node(node)
        if params is not None:
            if not isinstance(params, dict):
                raise ValueError(f"params must be a dict, got {params!r}")
            for name, _value in params.items():
                spec = target._spec(name)
                if spec is None:
                    raise ValueError(f"unknown parameter {name!r} on node {target.name!r}")
                if spec.read_only:
                    raise ValueError(
                        f"parameter {name!r} on node {target.name!r} is read-only: "
                        f"{spec.reason or 'bound in code'}"
                    )
                if not spec.settable:
                    raise ValueError(f"parameter {name!r} on node {target.name!r} is not settable")
        policy_override = None
        if policy is not None:
            if not isinstance(policy, dict):
                raise ValueError(f"policy must be a dict, got {policy!r}")
            policy_override = FlowExecutor._validated_policy_mapping(policy)
        if params:
            for name, value in params.items():
                spec = target._spec(name)
                spec.value = value
                spec.has_value = True
                spec.overridden = True
        if policy_override:
            target._override_policy.update(policy_override)
        if params or policy_override:
            graph.invalidate(target, rebuild=True)
        return target

    def reset_overrides(self, graph, node):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"reset_overrides() expects a FlowGraph, got {graph!r}")
        target = graph.lookup_target_node(node)
        for spec in target._specs:
            if spec.dependency is None:
                spec.value = spec.base
                spec.has_value = spec.base is not None or spec.has_default or not spec.required
                spec.overridden = False
                spec.plan_bound = False
        target._override_policy.clear()
        graph.invalidate(target, rebuild=True)
        return target

    # ------------------------------------------------------------ #
    # export_plan
    # ------------------------------------------------------------ #
    def export_plan(self, graph, path=None, *, values=False):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"export_plan() expects a FlowGraph, got {graph!r}")
        document = PlanDocument.build_plan_document(graph, values=values)
        if path is not None:
            PlanDocument.write_plan_document(document, path)
        return document

    # ------------------------------------------------------------ #
    # run
    # ------------------------------------------------------------ #
    def run(self, graph, *, cancel=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"run() expects a FlowGraph, got {graph!r}")
        if cancel is not None and not isinstance(cancel, threading.Event):
            raise ValueError(f"cancel must be a threading.Event or None, got {cancel!r}")
        FlowExecutor._validate_graph(graph)
        if Context.current_context() is not None:
            raise RuntimeError("run() is a top-level operation")
        if Context.in_process_worker():
            raise RuntimeError("run() inside a process worker is not supported")
        pool = self.ensure_pool()
        for node in graph.nodes:
            if node._has_value and node._provisional:
                node.clear_value()
            node._pass_obj = None
            node._pass_future = None
        run_id = Records.new_run_id(self.name or graph._root.name, fixed=self.fixed_clock)
        runlog = (
            RunLog(
                Path(self.log) / f"{run_id}.jsonl",
                summary=bool(self.summary),
                fixed_clock=bool(self.fixed_clock),
            )
            if self.log is not None
            else None
        )
        ctx = FlowContext(
            run_id=run_id,
            node_name=self.name or graph._root.name,
            graph=graph,
            runlog=runlog,
            executor=self,
            mode="run",
        )
        pass_ = Pass(
            ctx,
            graph,
            mode="run",
            process_mode=self.process_workers is not None,
        )
        started_clock = time.perf_counter()
        started = Records.utcnow()
        if cancel is not None and cancel.is_set():
            ctx.cancelled.set()
        watcher_stop = threading.Event()
        watcher = None
        if cancel is not None:
            watcher = threading.Thread(
                target=self.cancel_watcher,
                args=(cancel, pass_, watcher_stop),
                name="flow-cancel-watcher",
                daemon=True,
            )
            watcher.start()
        result_value = None
        error = None
        failed_nodes = ()
        cancelled = bool(ctx.cancelled.is_set())
        try:
            start_record = Records.run_start_record(
                run_id=run_id,
                node=self.name or graph._root.name,
                attempt=1,
                started=started,
                version=PACKAGE_VERSION,
                args=graph._root._call_args,
                kwargs=graph._root._call_kwargs,
                summary=bool(self.summary),
            )
            if runlog is not None:
                runlog.open()
                runlog.write(start_record)
            root_future = pass_.ensure_future(graph._root)
            if ctx.cancelled.is_set():
                pass_.cancel_node(graph._root)
            elif not root_future.cancelled():
                pass_.submit(graph._root, pool)
            run_failed = False
            while True:
                if cancel is not None and cancel.is_set():
                    pass_.cancel_all()
                for node in list(pass_.futures):
                    pass_.submit(node, pool)
                seen_version = pass_.completion_version()
                active = []
                seen_nodes = set()
                for node in (*graph.nodes, *pass_.futures):
                    marker = id(node)
                    if marker in seen_nodes:
                        continue
                    seen_nodes.add(marker)
                    completion = pass_.completion_for(node)
                    if completion is not None and not completion.done():
                        active.append(completion)
                if not active:
                    if not ctx.cancelled.is_set() and not run_failed:
                        missing_nodes = [node for node in graph.nodes if node not in pass_.futures]
                        if missing_nodes:
                            for node in missing_nodes:
                                future = pass_.ensure_future(node)
                                if not future.cancelled():
                                    pass_.submit(node, pool)
                            continue
                    if pass_.completion_version() != seen_version:
                        continue
                    break
                if not run_failed:
                    root_completion = pass_.completion_for(graph._root)
                    if root_completion is not None and root_completion.done():
                        root_failed = (
                            root_completion.cancelled()
                            or root_completion.exception() is not None
                        )
                        if root_failed and not cancelled and not ctx.cancelled.is_set():
                            if self._owned_pool is not None:
                                pass_.cancel_all(exclude=graph._root, mark_cancelled=False)
                            run_failed = True
                if all(completion.done() for completion in active):
                    continue
                pass_.wait_for_completion_change(seen_version)
            cancelled = bool(ctx.cancelled.is_set())
            result_value, error = Finalize.finalize_run(graph, pass_, run_failed=run_failed)
            if cancel is not None and cancel.is_set():
                cancelled = True
            if cancelled:
                status = "cancelled"
                error = None
            elif error is not None:
                status = "error"
            else:
                status = "ok"
            failed_nodes = Finalize.failed_node_paths(graph, pass_)
            ended = Records.utcnow()
            duration_ms = int((time.perf_counter() - started_clock) * 1000)
            ordered = Finalize.ordered_node_records(graph, pass_, run_failed=run_failed)
            end_record = Records.run_end_record(
                run_id=run_id,
                status=status,
                ended=ended,
                duration_ms=duration_ms,
                failed_nodes=failed_nodes,
                result=result_value,
                error=error,
                summary=bool(self.summary),
            )
            if runlog is not None:
                try:
                    for record in ordered:
                        runlog.write(record)
                    runlog.write(end_record)
                except Exception as exc:
                    raise RuntimeError(f"run-log write failed: {exc}") from exc
            run = Run(
                result=result_value if status == "ok" else None,
                run_id=run_id,
                node=self.name or graph._root.name,
                status=status,
                log=runlog.path if runlog is not None else None,
                duration_ms=duration_ms,
                attempt=1,
                started=started,
                ended=ended,
                error=error,
                failed_nodes=failed_nodes,
            )
            raw_records = [start_record, *ordered, end_record]
            graph.set_records(
                [RunLog.stamp_record(index, record) for index, record in enumerate(raw_records, 1)]
            )
            if status == "error":
                try:
                    error.run = run
                except Exception:  # pragma: no cover
                    pass
                raise error
            return run
        finally:
            watcher_stop.set()
            if watcher is not None:
                watcher.join(timeout=0.2)
            if runlog is not None:
                runlog.abandon()
                runlog.close()

    @staticmethod
    def cancel_watcher(cancel, pass_, stop_event):
        while not stop_event.is_set():
            if cancel.wait(0.01):
                if stop_event.is_set():
                    return
                pass_.cancel_all()
                pass_.notify_completion_change()
                return
