"""One flow operation: shared context/pass setup plus resolve and run lifecycles."""

from __future__ import annotations

import threading
import time
from pathlib import Path

from sequence_extensions.flow._internal.normalise import normalise_exception

from ..config.context import FlowContext
from ..graph import FlowNode, GraphNodes
from ..recording.records import Records
from ..recording.runlog import RunLog
from ..run import Run
from .finalize import Finalize
from .outcome import ChildResult
from .pass_engine import Pass

try:
    from ..version import __version__ as PACKAGE_VERSION
except ImportError:  # pragma: no cover
    PACKAGE_VERSION = "unknown"


class OperationSession:
    """Shared per-operation context and pass setup for construct/resolve/run."""

    def __init__(self, executor, graph, *, mode, run_id, node_name, runlog=None):
        self.executor = executor
        self.graph = graph
        self.mode = mode
        self.ctx = FlowContext(
            run_id=run_id,
            node_name=node_name,
            graph=graph,
            runlog=runlog,
            executor=executor,
            mode=mode,
        )
        self.ctx.session = self
        self.pass_ = None
        if mode in ("resolve", "run"):
            self.pass_ = Pass(
                self.ctx,
                graph,
                mode=mode,
                process_mode=executor.process_workers is not None,
            )

    def on_submitted(self, node):
        return None


class ResolveSession(OperationSession):
    """Resolve auto-resolve or explicitly targeted nodes through one pass."""

    def __init__(self, executor, graph):
        root_name = graph._root.name
        super().__init__(
            executor,
            graph,
            mode="resolve",
            run_id=f"{root_name}-resolve",
            node_name=root_name,
        )

    def resolve(self, node=None):
        pool = self.executor.ensure_pool()
        pass_ = self.pass_
        if node is not None:
            target = self.graph.lookup_target_node(node)
            if not target._has_value or target._needs_rebuild:
                self.resolve_one(target, pass_, pool)
            self.settle_pending(self.graph)
            return
        attempted = set()
        while True:
            candidates = [
                candidate
                for candidate in self.graph.nodes
                if candidate.auto_resolve
                and candidate not in attempted
                and (not candidate._has_value or candidate._needs_rebuild)
            ]
            if not candidates:
                break
            candidate = candidates[0]
            attempted.add(candidate)
            self.resolve_one(candidate, pass_, pool)

    @staticmethod
    def settle_pending(graph):
        changed = True
        while changed:
            changed = False
            for node in list(graph.nodes):
                if not node._pending_result_set or node._needs_rebuild:
                    continue
                resolved, complete, refs = GraphNodes.substitute_refs(node._pending_result)
                node._return_refs = refs
                if complete:
                    node.set_value(resolved, provisional=True)
                    changed = True

    def _resolve_pending_refs(self, node, pass_, pool, resolving):
        _resolved, _complete, refs = GraphNodes.substitute_refs(node._pending_result)
        node._return_refs = refs
        for ref in refs:
            if (
                isinstance(ref, FlowNode)
                and ref in self.graph.nodes
                and (not ref._has_value or ref._needs_rebuild)
            ):
                self.resolve_one(ref, pass_, pool, resolving, require_value=True)

    def resolve_one(self, node, pass_, pool, _resolving=None, require_value=False):
        if _resolving is None:
            _resolving = set()
        if node in _resolving:
            return
        _resolving.add(node)
        try:
            if (
                not node._has_value
                and not node._needs_rebuild
                and node._pending_result_set
            ):
                if require_value:
                    self._resolve_pending_refs(node, pass_, pool, _resolving)
                resolved, complete, refs = GraphNodes.substitute_refs(node._pending_result)
                node._return_refs = refs
                if complete:
                    node.set_value(resolved, provisional=True)
                return
            for dep in node.argument_deps():
                if not dep._has_value or dep._needs_rebuild:
                    self.resolve_one(dep, pass_, pool, _resolving, require_value=True)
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
                node._pending_result = result
                node._pending_result_set = True
                if require_value:
                    self._resolve_pending_refs(node, pass_, pool, _resolving)
                    resolved, complete, refs = GraphNodes.substitute_refs(
                        node._pending_result
                    )
                    node._return_refs = refs
                    if complete:
                        node.set_value(resolved, provisional=True)
        finally:
            _resolving.discard(node)


class RunSession(OperationSession):
    """Own one run: run log, cancellation watch, drive loop, finalization, verdict."""

    def __init__(self, executor, graph, *, cancel):
        self.cancel = cancel
        self.run_name = executor.name or graph._root.name
        self.pool = executor.ensure_pool()
        for node in graph.nodes:
            if node._has_value and node._provisional:
                node.clear_value()
            node._pending_result = None
            node._pending_result_set = False
            future = getattr(node, "_future", None)
            if future is not None:
                future.clear_state()
        self.run_id = Records.new_run_id(self.run_name, fixed=executor.fixed_clock)
        self.runlog = (
            RunLog(
                Path(executor.log) / f"{self.run_id}.jsonl",
                summary=bool(executor.summary),
                fixed_clock=bool(executor.fixed_clock),
            )
            if executor.log is not None
            else None
        )
        super().__init__(
            executor,
            graph,
            mode="run",
            run_id=self.run_id,
            node_name=self.run_name,
            runlog=self.runlog,
        )

    def on_submitted(self, node):
        if self.mode != "run" or self.ctx.pass_obj is None:
            return
        pass_ = self.ctx.pass_obj
        future = pass_.ensure_future(node)
        if self.ctx.cancelled.is_set() or future.cancelled():
            pass_.cancel_node(node)
            return
        pass_.submit(node, self.executor.ensure_pool())

    def run(self):
        graph = self.graph
        pass_ = self.pass_
        ctx = self.ctx
        runlog = self.runlog
        cancel = self.cancel
        summary = bool(self.executor.summary)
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
                run_id=self.run_id,
                node=self.run_name,
                attempt=1,
                started=started,
                version=PACKAGE_VERSION,
                args=graph._root._call_args,
                kwargs=graph._root._call_kwargs,
                summary=summary,
            )
            if runlog is not None:
                runlog.open()
                runlog.write(start_record)
            root_future = pass_.ensure_future(graph._root)
            if ctx.cancelled.is_set():
                pass_.cancel_node(graph._root)
            elif not root_future.cancelled():
                pass_.submit(graph._root, self.pool)
            run_failed = False
            while True:
                if cancel is not None and cancel.is_set():
                    pass_.cancel_all()
                for node in list(pass_.futures):
                    pass_.submit(node, self.pool)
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
                                    pass_.submit(node, self.pool)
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
                            if self.executor._owned_pool is not None:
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
                run_id=self.run_id,
                status=status,
                ended=ended,
                duration_ms=duration_ms,
                failed_nodes=failed_nodes,
                result=result_value,
                error=error,
                summary=summary,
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
                run_id=self.run_id,
                node=self.run_name,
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
                [
                    RunLog.stamp_record(index, record)
                    for index, record in enumerate(raw_records, 1)
                ]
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
