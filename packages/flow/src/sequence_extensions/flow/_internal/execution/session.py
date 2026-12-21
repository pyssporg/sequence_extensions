"""One flow operation: shared context/pass setup plus resolve and run lifecycles."""

from __future__ import annotations

import concurrent.futures
import threading
import time
from pathlib import Path

from sequence_extensions.flow._internal.normalise import normalise_exception

from ..config.context import Context, FlowContext
from ..graph import GraphNodes
from ..occurrences import occurrence_of
from ..recording.records import Records
from ..recording.runlog import RunLog
from ..run import Run
from .finalize import Finalize
from .node_future import NodeFuture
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
        if self.pass_ is not None:
            self.pass_.register_node(node, sync=True)
        return None


class ResolveSession(OperationSession):
    """Resolve auto-resolve or explicitly targeted nodes with provisional values."""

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
        self.pass_.prepare_nodes(self.graph.nodes, clear=False)
        if node is not None:
            target = self.graph.lookup_target_node(node)
            if not target._has_value or target._needs_rebuild:
                self.resolve_one(target, set())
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
            self.resolve_one(candidate, set())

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

    def _resolve_pending_refs(self, node, resolving):
        _resolved, _complete, refs = GraphNodes.substitute_refs(node._pending_result)
        node._return_refs = refs
        for ref in refs:
            ref_node = occurrence_of(ref)
            if (
                ref_node is not None
                and ref_node in self.graph.nodes
                and (not ref_node._has_value or ref_node._needs_rebuild)
            ):
                self.resolve_one(ref_node, resolving, require_value=True)

    def resolve_one(self, node, resolving, *, require_value=False):
        if node in resolving:
            return
        resolving.add(node)
        try:
            if (
                not node._has_value
                and not node._needs_rebuild
                and node._pending_result_set
            ):
                if require_value:
                    self._resolve_pending_refs(node, resolving)
                resolved, complete, refs = GraphNodes.substitute_refs(node._pending_result)
                node._return_refs = refs
                if complete:
                    node.set_value(resolved, provisional=True)
                return
            for dep in node.argument_deps():
                dep_node = occurrence_of(dep)
                if dep_node is not None and (not dep_node._has_value or dep_node._needs_rebuild):
                    self.resolve_one(dep_node, resolving, require_value=True)
            future = self.pass_.register_node(node, sync=True)
            overrides = {}
            for spec in node._specs:
                if spec.dependency is None:
                    continue
                dep_node = occurrence_of(spec.dependency)
                if dep_node is not None and dep_node._has_value:
                    overrides[spec.name] = dep_node._value
            if overrides:
                future.override(**overrides)
            try:
                result = future.run()
                result = ChildResult.unwrap(result)
            except BaseException as exc:
                node._error = normalise_exception(exc)
                node.clear_value()
                NodeFuture.sync(node, self.ctx, force=True)
                raise
            NodeFuture.sync(node, self.ctx, force=True)
            resolved, complete, refs = GraphNodes.substitute_refs(result)
            node._return_refs = refs
            if complete:
                node.set_value(resolved, provisional=True)
            else:
                node.clear_value()
                node._pending_result = result
                node._pending_result_set = True
                if require_value:
                    self._resolve_pending_refs(node, resolving)
                    resolved, complete, refs = GraphNodes.substitute_refs(
                        node._pending_result
                    )
                    node._return_refs = refs
                    if complete:
                        node.set_value(resolved, provisional=True)
        finally:
            resolving.discard(node)


class RunSession(OperationSession):
    """Own one run: run log, cancellation watch, evaluation, finalization, verdict."""

    def __init__(self, executor, graph, *, cancel):
        self.cancel = cancel
        self.run_name = executor.name or graph._root.name
        self.pool = executor.ensure_pool()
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
        self.pass_.prepare_nodes(graph.nodes, clear=True)

    def on_submitted(self, node):
        if self.mode != "run" or self.ctx.pass_obj is None:
            return
        self.pass_.register_node(node, sync=True)
        parent = Context.current_node()
        if parent is not None and parent is not node:
            if node not in parent._eager_children:
                parent._eager_children.append(node)
        if not self.ctx.cancelled.is_set():
            self.pass_.start_eager(node)

    def _drain_detached(self, root, *, skip=False):
        if skip:
            return
        self.pass_.wait_all_eager()
        attempted = set()
        while True:
            candidate = None
            for node in list(self.graph.nodes):
                if node is root or node in attempted:
                    continue
                future = node._future
                if future is None:
                    continue
                if self.pass_.resolved_for(node) is not None:
                    continue
                if self.ctx.cancelled.is_set():
                    return
                candidate = node
                break
            if candidate is None:
                return
            attempted.add(candidate)
            self.pass_.register_node(candidate, sync=True)
            try:
                evaluation = self.pool.submit(candidate._future)
            except BaseException as exc:
                self.pass_.dispatch_errors[candidate] = exc
                continue
            self.pass_._evaluation = evaluation
            try:
                evaluation.result()
            except BaseException:
                pass
            finally:
                if self.pass_._evaluation is evaluation:
                    self.pass_._evaluation = None
            self.pass_.wait_all_eager()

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
        watcher_done = threading.Event()
        watcher = None
        if cancel is not None:
            watcher = threading.Thread(
                target=self.cancel_watcher,
                args=(cancel, pass_, watcher_stop, watcher_done),
                name="flow-cancel-watcher",
                daemon=True,
            )
            watcher.start()
        result_value = None
        error = None
        failed_nodes = ()
        run_failed = False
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
            root = graph._root
            root_future = pass_.future_for(root)
            eval_cancelled = False
            eval_error = None
            if ctx.cancelled.is_set():
                pass_.cancel_all()
            else:
                try:
                    evaluation = self.pool.submit(root_future)
                except BaseException as exc:
                    eval_error = exc
                    pass_.dispatch_errors[root] = exc
                    run_failed = True
                else:
                    pass_._evaluation = evaluation
                    if ctx.cancelled.is_set():
                        evaluation.cancel()
                    try:
                        evaluation.result()
                    except concurrent.futures.CancelledError:
                        eval_cancelled = True
                    except BaseException as exc:
                        eval_error = exc
            if (
                self.cancel is not None and self.cancel.is_set()
            ) or ctx.cancelled.is_set():
                watcher_done.wait(5)
            root_failed = bool(eval_cancelled or eval_error is not None)
            if root_failed and not ctx.cancelled.is_set():
                root_state = pass_.attempt_states_for(root)
                timed_out = any(state.timed_out for state in root_state)
                if self.executor._owned_pool is not None:
                    pass_.cancel_all(exclude=root, mark_cancelled=False)
                    pass_.record_fallback_outcomes()
                    run_failed = True
                elif not timed_out:
                    self._drain_detached(root)
            elif not ctx.cancelled.is_set():
                self._drain_detached(root)
            result_value, error = Finalize.finalize_run(
                graph, pass_, run_failed=run_failed
            )
            if error is None and eval_error is not None and not ctx.cancelled.is_set():
                error = normalise_exception(eval_error)
            cancelled = bool(ctx.cancelled.is_set())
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
    def cancel_watcher(cancel, pass_, stop_event, done_event):
        try:
            while not stop_event.is_set():
                if cancel.wait(0.01):
                    if stop_event.is_set():
                        return
                    pass_.request_cancel()
                    return
        finally:
            done_event.set()
