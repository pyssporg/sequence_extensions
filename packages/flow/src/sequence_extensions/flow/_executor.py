"""FlowExecutor, Run, and the top-level graph operations."""

from __future__ import annotations

import concurrent.futures
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from sequence_extensions.futures import GraphPool, normalise_exception

from ._config.context import (
    RunContext,
    current_run,
    execution_scope,
    frame_scope,
    in_process_worker,
)
from ._config.options import (
    DEFAULT_LOG_DIR,
    DEFAULT_MAX_WORKERS,
    UNSET,
    _check_bool,
    _check_int,
    _check_str,
    validate_node_policy,
)
from ._execution.attempt import _unwrap
from ._execution.finalize import failed_node_paths, finalize_run, ordered_records
from ._execution.pass_engine import _Pass
from ._graph import (
    FlowGraph,
    FlowNode,
    _flatten_nodes,
    _resolve_refs,
)
from ._params import _build_root_specs, _declared_policy
from ._planning.binding import prepare_plan, root_inputs_from_plan
from ._planning.document import (
    build_plan_document,
    decode_plan,
    load_plan_document,
    validate_plan_document,
    write_plan_document,
)
from ._recording.records import (
    new_run_id,
    run_end_record,
    run_start_record,
    utcnow,
)
from ._recording.runlog import RunLog, _stamp_record

try:
    from ._version import __version__ as _PACKAGE_VERSION
except ImportError:  # pragma: no cover
    _PACKAGE_VERSION = "unknown"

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


def _validated_policy_mapping(policy):
    if not isinstance(policy, dict):
        raise ValueError(f"policy must be a dict, got {policy!r}")
    unknown = set(policy) - {"retries", "retry_delay_seconds", "timeout"}
    if unknown:
        raise ValueError(f"unknown policy key(s) {sorted(unknown)}")
    validate_node_policy(
        policy.get("retries", UNSET),
        policy.get("retry_delay_seconds", UNSET),
        policy.get("timeout", UNSET),
    )
    return dict(policy)


class FlowExecutor:
    """The flow executor: graph operations, default pool, and run lifecycle."""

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
            if not isinstance(pool, GraphPool):
                raise ValueError(f"pool must be a GraphPool or None, got {pool!r}")
            if process_workers is not None:
                raise ValueError("choose either pool= or process_workers=, not both")
        _check_int(max_workers, "max_workers", minimum=1)
        if process_workers is not None:
            _check_int(process_workers, "process_workers", minimum=1)
        if log == "":
            log = None
        if log is not None and not isinstance(log, (str, Path)):
            raise ValueError(f"log must be a directory path, None, or '', got {log!r}")
        _check_bool(summary, "summary")
        _check_bool(fixed_clock, "fixed_clock")
        if name is not None:
            _check_str(name, "name")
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
        self._ensure_pool()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._close_owned_pool()
        return None

    def _ensure_pool(self):
        if self.pool is not None:
            return self.pool
        if self._owned_pool is None:
            workers = (
                self.process_workers if self.process_workers is not None else self.max_workers
            )
            self._owned_pool = GraphPool(max_workers=workers)
        return self._owned_pool

    def _close_owned_pool(self):
        if self._owned_pool is not None:
            self._owned_pool.close()
            self._owned_pool = None

    def _on_submitted(self, node, ctx):
        if ctx.mode != "run" or ctx.pass_obj is None:
            return
        pass_ = ctx.pass_obj
        future = pass_.ensure_future(node)
        if ctx.cancelled.is_set():
            if not future.future.done():
                future.cancel()
            return
        if not future.future.cancelled():
            try:
                self._ensure_pool().bind(future)
            except Exception as exc:
                future._settle(exc)

    # ------------------------------------------------------------ #
    # construct
    # ------------------------------------------------------------ #
    def construct(self, node, *args, plan=None, **kwargs):
        if not getattr(node, "_is_node_function", False):
            raise TypeError(f"construct() expects a @node function, got {node!r}")
        if current_run() is not None:
            raise RuntimeError(
                "construct() is a top-level operation; a node body composes nodes "
                "by submitting them and returning a future"
            )
        if in_process_worker():
            raise RuntimeError("construct() inside a process worker is not supported")
        if plan is not None:
            if args or kwargs:
                raise ValueError("construct() with plan= gets its root inputs from the plan")
            document = validate_plan_document(load_plan_document(plan))
            decoded = decode_plan(document)
            args, kwargs = root_inputs_from_plan(node, decoded)
        else:
            decoded = None
        root_specs, layout, _bound = _build_root_specs(node, args, kwargs)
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
            declared_policy=_declared_policy(node),
        )
        root._parent_attempt = None
        graph = FlowGraph(root)
        root._graph = graph
        ctx = RunContext(
            run_id=f"{node.name}-construct",
            node_name=node.name,
            graph=graph,
            executor=self,
            mode="construct",
        )
        if decoded is not None:
            prepare_plan(graph, node, decoded, root_specs)
        root._runtime_param_values = root._runtime_args_map(args, kwargs)
        result = None
        try:
            with frame_scope():
                with execution_scope(
                    ctx=ctx,
                    path=root.path,
                    node=root,
                    attempt=None,
                    process_worker=False,
                    in_body=True,
                ):
                    result = node.fn(*args, **kwargs)
        except Exception:
            result = None
        refs = []
        _flatten_nodes(result, refs)
        root._return_refs = refs
        return graph

    # ------------------------------------------------------------ #
    # resolve / set_auto_resolve
    # ------------------------------------------------------------ #
    def resolve(self, graph, node=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"resolve() expects a FlowGraph, got {graph!r}")
        pool = self._ensure_pool()
        ctx = RunContext(
            run_id=f"{graph._root.name}-resolve",
            node_name=graph._root.name,
            graph=graph,
            executor=self,
            mode="resolve",
        )
        pass_ = _Pass(
            ctx,
            graph,
            mode="resolve",
            process_mode=self.process_workers is not None,
        )
        if node is not None:
            target = graph._resolve_target(node)
            if not target._has_value or target._needs_rebuild:
                self._resolve_one(target, pass_, pool)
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
            self._resolve_one(candidate, pass_, pool)

    def _resolve_one(self, node, pass_, pool):
        future = pass_.ensure_future(node)
        if pass_.ctx.cancelled.is_set():
            future.cancel()
            return
        if not future.future.cancelled():
            pool.bind(future)
        try:
            result = _unwrap(future.result())
        except BaseException as exc:
            node._error = normalise_exception(exc)
            node._clear_value()
            raise
        if node._kind == "gather":
            node._set_value(result, provisional=True)
            return
        resolved, complete, refs = _resolve_refs(result)
        node._return_refs = refs
        if complete:
            node._set_value(resolved, provisional=True)
        else:
            node._clear_value()

    def set_auto_resolve(self, graph, node):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"set_auto_resolve() expects a FlowGraph, got {graph!r}")
        target = graph._resolve_target(node)
        target.auto_resolve = True
        return target

    # ------------------------------------------------------------ #
    # override / reset
    # ------------------------------------------------------------ #
    def override(self, graph, node, *, params=None, policy=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"override() expects a FlowGraph, got {graph!r}")
        target = graph._resolve_target(node)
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
                    raise ValueError(
                        f"parameter {name!r} on node {target.name!r} is not settable"
                    )
        policy_override = None
        if policy is not None:
            if not isinstance(policy, dict):
                raise ValueError(f"policy must be a dict, got {policy!r}")
            policy_override = _validated_policy_mapping(policy)
        if params:
            for name, value in params.items():
                spec = target._spec(name)
                spec.value = value
                spec.has_value = True
                spec.overridden = True
        if policy_override:
            target._override_policy.update(policy_override)
        if params or policy_override:
            graph._invalidate(target, rebuild=True)
        return target

    def reset(self, graph, node):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"reset() expects a FlowGraph, got {graph!r}")
        target = graph._resolve_target(node)
        for spec in target._specs:
            if spec.dependency is None:
                spec.value = spec.base
                spec.has_value = spec.base is not None or spec.has_default or not spec.required
                spec.overridden = False
                spec.plan_bound = False
        target._override_policy.clear()
        graph._invalidate(target, rebuild=True)
        return target

    # ------------------------------------------------------------ #
    # export
    # ------------------------------------------------------------ #
    def export(self, graph, path=None, *, values=False):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"export() expects a FlowGraph, got {graph!r}")
        document = build_plan_document(graph, values=values)
        if path is not None:
            write_plan_document(document, path)
        return document

    # ------------------------------------------------------------ #
    # run
    # ------------------------------------------------------------ #
    def run(self, graph, *, cancel=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"run() expects a FlowGraph, got {graph!r}")
        if cancel is not None and not isinstance(cancel, threading.Event):
            raise ValueError(f"cancel must be a threading.Event or None, got {cancel!r}")
        if current_run() is not None:
            raise RuntimeError("run() is a top-level operation")
        if in_process_worker():
            raise RuntimeError("run() inside a process worker is not supported")
        pool = self._ensure_pool()
        for node in graph.nodes:
            if node._has_value and node._provisional:
                node._clear_value()
            node._pass_obj = None
            node._pass_future = None
        run_id = new_run_id(self.name or graph._root.name, fixed=self.fixed_clock)
        runlog = (
            RunLog(
                Path(self.log) / f"{run_id}.jsonl",
                summary=bool(self.summary),
                fixed_clock=bool(self.fixed_clock),
            )
            if self.log is not None
            else None
        )
        ctx = RunContext(
            run_id=run_id,
            node_name=self.name or graph._root.name,
            graph=graph,
            runlog=runlog,
            executor=self,
            mode="run",
        )
        pass_ = _Pass(
            ctx,
            graph,
            mode="run",
            process_mode=self.process_workers is not None,
        )
        started_clock = time.perf_counter()
        started = utcnow()
        if cancel is not None and cancel.is_set():
            ctx.cancelled.set()
        watcher_stop = threading.Event()
        watcher = None
        if cancel is not None:
            watcher = threading.Thread(
                target=self._cancel_watcher,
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
            start_record = run_start_record(
                run_id=run_id,
                node=self.name or graph._root.name,
                attempt=1,
                started=started,
                version=_PACKAGE_VERSION,
                args=graph._root._call_args,
                kwargs=graph._root._call_kwargs,
                summary=bool(self.summary),
            )
            if runlog is not None:
                runlog.open()
                runlog.write(start_record)
            root_future = pass_.ensure_future(graph._root)
            if ctx.cancelled.is_set():
                root_future.cancel()
            elif not root_future.future.cancelled():
                pool.bind(root_future)
            run_failed = False
            while True:
                if cancel is not None and cancel.is_set():
                    pass_.cancel_all()
                active = []
                for node in list(graph.nodes):
                    future = pass_.futures.get(node)
                    if future is not None and not future.future.done():
                        active.append(future.future)
                if not active:
                    if not ctx.cancelled.is_set() and not run_failed:
                        missing_nodes = [
                            node for node in graph.nodes if node not in pass_.futures
                        ]
                        if missing_nodes:
                            for node in missing_nodes:
                                future = pass_.ensure_future(node)
                                if not future.future.cancelled():
                                    pool.bind(future)
                            continue
                    break
                done, _ = concurrent.futures.wait(
                    active, timeout=0.02, return_when=concurrent.futures.FIRST_COMPLETED
                )
                if not run_failed and graph._root in pass_.futures:
                    root_inner = pass_.futures[graph._root].future
                    if root_inner.done():
                        root_failed = (
                            root_inner.cancelled() or root_inner.exception() is not None
                        )
                        if root_failed and not cancelled and not ctx.cancelled.is_set():
                            if self._owned_pool is not None or pool is self._owned_pool:
                                pass_.cancel_all(
                                    exclude=graph._root, mark_cancelled=False
                                )
                            run_failed = True
                if done:
                    time.sleep(0)
            cancelled = bool(ctx.cancelled.is_set())
            result_value, error = finalize_run(graph, pass_, run_failed=run_failed)
            if cancel is not None and cancel.is_set():
                cancelled = True
            if cancelled:
                status = "cancelled"
                error = None
            elif error is not None:
                status = "error"
            else:
                status = "ok"
            failed_nodes = failed_node_paths(graph, pass_)
            ended = utcnow()
            duration_ms = int((time.perf_counter() - started_clock) * 1000)
            ordered = ordered_records(graph, pass_, run_failed=run_failed)
            end_record = run_end_record(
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
            graph._set_records(
                [_stamp_record(index, record) for index, record in enumerate(raw_records, 1)]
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
    def _cancel_watcher(cancel, pass_, stop_event):
        while not stop_event.is_set():
            if cancel.wait(0.01):
                pass_.cancel_all()
                return
