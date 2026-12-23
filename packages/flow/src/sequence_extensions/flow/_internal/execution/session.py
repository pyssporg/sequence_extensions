"""One flow operation: shared context/pass setup plus resolve and run lifecycles."""

from __future__ import annotations

import concurrent.futures
import threading
import time
from pathlib import Path

from sequence_extensions.flow._internal.normalise import normalise_exception
from sequence_extensions.futures import RecursiveFuture

from ..config.context import FlowContext
from ..graph import GraphNodes
from ..planning.resolution import NodeResolver
from ..recording.records import Records
from ..recording.runlog import RunLog
from ..run import Run
from .finalize import Finalize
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
            )

    def on_submitted(self, node):
        if self.pass_ is not None:
            self.pass_.register_node(node, sync=True)
        return None


class ResolveSession(OperationSession):
    """Resolve auto-resolve or explicitly targeted nodes; return a provisional snapshot."""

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
        explicit = node is not None
        self.pass_.prepare_nodes(self.graph.nodes, clear=False)
        if explicit:
            target = self.graph.lookup_target_node(node)
            if not self._complete(target):
                self._evaluate(target, set())
            return self._snapshot()
        if self.graph._plan_synchronized:
            while True:
                candidates = [
                    candidate
                    for candidate in self.graph.nodes
                    if candidate.auto_resolve and not candidate._structural_expanded
                ]
                candidate = next(
                    (
                        item
                        for item in candidates
                        if all(self._complete(dep) for dep in item.argument_deps())
                    ),
                    None,
                )
                if candidate is None:
                    break
                self._evaluate(candidate, set())
            return self._snapshot()
        attempted = set()
        while True:
            candidates = [
                candidate
                for candidate in self.graph.nodes
                if candidate.auto_resolve
                and candidate not in attempted
                and not self._complete(candidate)
            ]
            if not candidates:
                break
            candidate = candidates[0]
            attempted.add(candidate)
            self._evaluate(candidate, set())
        return self._snapshot()

    @staticmethod
    def _complete(node):
        return GraphNodes.resolved_value(node)[1]

    def _evaluate(self, node, resolving):
        if node in resolving:
            return
        resolving.add(node)
        try:
            self.pass_.register_node(node, sync=True)
            future = node._future
            if future is None:
                return
            if future.done():
                if future.cancelled() or future.exception() is not None:
                    future.clear_state()
                else:
                    return
            for dep in node.argument_deps():
                if not self._complete(dep):
                    self._evaluate(dep, resolving)
            try:
                if self._needs_pool(node):
                    evaluation = self.executor.ensure_pool().submit(future)
                    evaluation.result()
                else:
                    future.run()
            except BaseException:
                future.clear_state()
                raise
        finally:
            resolving.discard(node)

    @staticmethod
    def _needs_pool(node):
        for dep in node.argument_deps():
            future = dep._future
            if future is None or not future.done() or future.cancelled():
                continue
            try:
                if future.exception() is not None:
                    continue
                raw = future.result()
            except BaseException:
                continue
            if isinstance(raw, (RecursiveFuture, concurrent.futures.Future)):
                return True
        return False

    def _snapshot(self):
        out = {}
        for node in self.graph.nodes:
            value, complete = GraphNodes.resolved_value(node)
            if complete:
                out[node] = value
        return out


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
        self._lifecycle_lock = threading.Lock()
        self._evaluation = None
        self._run_finished = False

    def on_submitted(self, node):
        if self.mode != "run" or self.ctx.pass_obj is None:
            return
        self.pass_.register_node(node, sync=True)

    def run(self):
        graph = self.graph
        pass_ = self.pass_
        ctx = self.ctx
        runlog = self.runlog
        cancel = self.cancel
        started_clock = time.perf_counter()
        started = Records.utcnow()
        watcher_stop = threading.Event()
        watcher = None
        if cancel is not None:
            watcher = threading.Thread(
                target=self.cancel_watcher,
                args=(cancel, self, watcher_stop),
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
            )
            if runlog is not None:
                runlog.open()
                runlog.write(start_record)
            root = graph._root
            root_future = pass_.future_for(root)
            evaluation = None
            eval_error = None
            with self._lifecycle_lock:
                if ctx.cancelled.is_set():
                    self._run_finished = True
                elif cancel is not None and cancel.is_set():
                    ctx.cancelled.set()
                    self._run_finished = True
                else:
                    try:
                        evaluation = self.pool.submit(root_future)
                    except BaseException as exc:
                        eval_error = exc
                        pass_.dispatch_errors[root] = exc
                        run_failed = True
                        self._run_finished = True
                    else:
                        self._evaluation = evaluation
            if evaluation is not None:
                try:
                    evaluation.result()
                except BaseException as exc:
                    eval_error = exc
                finally:
                    with self._lifecycle_lock:
                        self._run_finished = True
            if eval_error is None and not ctx.cancelled.is_set():
                eval_error = NodeResolver.unconsumed_override_error(graph)
            result_value, error = Finalize.finalize_run(graph, pass_, run_failed=run_failed)
            if error is None and eval_error is not None and not ctx.cancelled.is_set():
                error = normalise_exception(eval_error)
            if error is None and not ctx.cancelled.is_set():
                resolved = GraphNodes.outcome(root)
                if resolved is None or resolved.status != "ok":
                    error = RuntimeError("run completed without a resolved root result")
            if ctx.cancelled.is_set():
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
            with self._lifecycle_lock:
                self._run_finished = True
            watcher_stop.set()
            if watcher is not None:
                watcher.join(timeout=0.2)
            if runlog is not None:
                runlog.abandon()
                runlog.close()

    def request_cancel(self):
        """Accept one active run cancellation and delegate its exact evaluation."""
        with self._lifecycle_lock:
            if self._run_finished:
                return False
            evaluation = self._evaluation
            if evaluation is None:
                self.ctx.cancelled.set()
                self._run_finished = True
                return True
            if evaluation.done() or not evaluation.cancel():
                return False
            self.ctx.cancelled.set()
            self._run_finished = True
            return True

    @staticmethod
    def cancel_watcher(cancel, session, stop_event):
        while not stop_event.is_set():
            if cancel.wait(0.01):
                if not stop_event.is_set():
                    session.request_cancel()
                return
