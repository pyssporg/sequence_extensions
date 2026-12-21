"""Run/resolve pass over native RecursiveFuture occurrences and record groups."""

from __future__ import annotations

import concurrent.futures
import threading

from sequence_extensions.futures import RecursiveFuture

from ..graph import GraphNodes
from ..occurrences import occurrence_of
from .attempt import AttemptExecution, AttemptRecords, AttemptState
from .gather import Gather
from .node_future import NodeFuture
from .outcome import ChildFailure, PartialResult


class Pending:
    __slots__ = ("attempt", "state")

    def __init__(self, attempt, state=None):
        self.attempt = attempt
        self.state = state


class RecordGroup:
    __slots__ = ("entries", "pending")

    def __init__(self):
        self.entries = []
        self.pending = None


class ResolvedOutcome:
    """One occurrence's resolved outcome recorded from futures' on_resolved hook."""

    __slots__ = ("status", "value", "error", "origin")

    def __init__(self, status, value, error, origin):
        self.status = status
        self.value = value
        self.error = error
        self.origin = origin

    def result(self):
        if self.status == "ok":
            return self.value
        if self.status == "error":
            raise self.error
        raise concurrent.futures.CancelledError()


class Pass:
    """One run or resolve operation over flow occurrence metadata."""

    def __init__(self, ctx, graph, *, mode, process_mode=False):
        self.ctx = ctx
        self.graph = graph
        self.mode = mode
        self.process_mode = bool(process_mode)
        ctx.pass_obj = self
        self.futures = {}
        self.states = {}
        self.groups = {}
        self.final_errors = {}
        self.dispatch_errors = {}
        self.node_call_args = {}
        self.resolved = {}
        self.resolve_target = None
        self._evaluation = None
        self._lock = threading.RLock()

    def record_group(self, node):
        group = self.groups.get(node)
        if group is None:
            group = RecordGroup()
            self.groups[node] = group
        return group

    def add_record(self, node, record):
        self.record_group(node).entries.append(record)

    def attempt_states_for(self, node):
        return self.states.setdefault(node, [])

    def register_node(self, node, *, sync=False, force=False):
        with self._lock:
            if sync:
                NodeFuture.sync(node, self.ctx, force=force)
            future = node._future
            node._active_pass = self
            self.futures[node] = future
            self.node_call_args[node] = (tuple(node._call_args), dict(node._call_kwargs))
            return future

    def prepare_nodes(self, nodes, *, clear=False):
        for node in list(nodes):
            self.register_node(node, sync=True)
            if clear:
                future = node._future
                if future is not None:
                    future.clear_state()

    def future_for(self, node):
        with self._lock:
            return self.futures.get(node, node._future if node is not None else None)

    def resolved_for(self, node):
        with self._lock:
            return self.resolved.get(node)

    def on_future_resolved(self, node, status, value, error, origin):
        with self._lock:
            self.resolved[node] = ResolvedOutcome(status, value, error, origin)

    def run_node_body(self, node, args, kwargs):
        args, kwargs = AttemptExecution.unwrap_args(args, kwargs)
        if self.mode == "resolve":
            args = tuple(self._resolve_wrapped(a) for a in args)
            kwargs = {k: self._resolve_wrapped(v) for k, v in kwargs.items()}
        states = self.attempt_states_for(node)
        state = AttemptState.new_state(args, kwargs, states)

        def before():
            if self.graph.needs_rebuild(node):
                self.graph.prune_descendants(node)
                self.graph.clear_rebuild(node)

        result = AttemptExecution.run_body(
            self.ctx,
            node,
            state,
            args,
            kwargs,
            process_worker=False,
            before=before,
        )
        if self.mode == "run" or (self.mode == "resolve" and node is not self.resolve_target):
            return self.convert_result_for_run(node, result, state)
        if self.mode == "resolve":
            refs = []
            GraphNodes.flatten_nodes(result, refs)
            node._return_refs = refs
            return PartialResult(result)
        return result

    @staticmethod
    def _resolve_wrapped(value):
        occurrence = occurrence_of(value)
        if occurrence is None:
            return value
        resolved, complete = GraphNodes.resolved_value(occurrence)
        return resolved if complete else value

    def convert_result_for_run(self, node, result, state):
        refs = []
        GraphNodes.flatten_nodes(result, refs)
        node._return_refs = refs
        occurrence = occurrence_of(result)
        if occurrence is not None:
            returned = occurrence._future
        elif isinstance(result, (RecursiveFuture, concurrent.futures.Future)):
            returned = result
        elif Gather.contains_dependency(result):
            deps = []
            template = Gather.scan_template(result, deps)
            dep_futures = []
            for dep in deps:
                dep_occurrence = occurrence_of(dep)
                dep_futures.append(
                    dep_occurrence._future if dep_occurrence is not None else dep
                )
            returned = RecursiveFuture(
                AttemptExecution.collect_unwrapped, template, *dep_futures, process=False
            )
        else:
            return result
        state.returned = returned
        return returned

    def on_future_attempt(self, node, attempt, status, error, duration):
        if self.mode != "run" or node._kind == "gather":
            return
        self.record_attempt(node, attempt, status, error, duration)

    def state_for(self, node, attempt):
        states = self.states.get(node)
        if states and 0 < attempt <= len(states):
            return states[attempt - 1]
        return None

    def record_attempt(self, node, attempt, status, error, duration):
        group = self.record_group(node)
        state = self.state_for(node, attempt)
        process_child = bool(getattr(node, "_future_process", False))
        if status == "ok":
            if process_child or (state is not None and state.returned is not None):
                group.pending = Pending(attempt, state)
                return
            group.entries.append(
                AttemptRecords.node_attempt_record(
                    self.ctx,
                    node,
                    state=state,
                    attempt=attempt,
                    status=status,
                    error=error,
                    duration=duration,
                )
            )
            return
        if status == "error" and isinstance(error, ChildFailure):
            for rec in (*error.records, error.draft):
                group.entries.append(AttemptRecords.patch_child_record(rec, node, attempt))
            return
        fallback_args, fallback_kwargs = self.node_call_args.get(node, ((), {}))
        group.entries.append(
            AttemptRecords.node_attempt_record(
                self.ctx,
                node,
                state=state,
                attempt=attempt,
                status=status,
                error=error,
                duration=duration,
                fallback_args=fallback_args,
                fallback_kwargs=fallback_kwargs,
            )
        )

    # ------------------------------------------------------------ #
    # Cancellation helpers
    # ------------------------------------------------------------ #
    def request_cancel(self):
        self.cancel_all()

    def cancel_node(self, node):
        future = self.future_for(node)
        if future is not None and not future.done():
            try:
                future.cancel()
            except Exception:
                pass

    def cancel_all(self, *, exclude=None, mark_cancelled=True):
        if mark_cancelled:
            self.ctx.cancelled.set()
        nodes = list(self.futures)
        root = getattr(self.graph, "_root", None)
        for node in nodes:
            if node is root or (exclude is not None and node is exclude):
                continue
            self.cancel_node(node)
        if root is not None and (exclude is None or root is not exclude):
            self.cancel_node(root)
        evaluation = self._evaluation
        if evaluation is not None:
            evaluation.cancel()
