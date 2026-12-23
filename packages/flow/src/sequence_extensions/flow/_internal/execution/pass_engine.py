"""Run/resolve pass over native RecursiveFuture occurrences and record groups."""

from __future__ import annotations

import threading

from ..occurrences import occurrence_of
from .attempt import AttemptExecution, AttemptRecords, AttemptState
from .gather import Gather
from .node_future import NodeFuture
from .outcome import ChildFailure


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


class Pass:
    """One run or resolve operation over flow occurrence metadata."""

    def __init__(self, ctx, graph, *, mode):
        self.ctx = ctx
        self.graph = graph
        self.mode = mode
        ctx.pass_obj = self
        self.states = {}
        self.groups = {}
        self.dispatch_errors = {}
        self._lock = threading.RLock()

    def record_group(self, node):
        group = self.groups.get(node)
        if group is None:
            group = RecordGroup()
            self.groups[node] = group
        return group

    def attempt_states_for(self, node):
        return self.states.setdefault(node, [])

    def register_node(self, node, *, sync=False, force=False):
        with self._lock:
            if sync:
                NodeFuture.sync(node, self.ctx, force=force)
            future = node._future
            node._active_pass = self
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
            return node._future if node is not None else None

    def run_node_body(self, node, args, kwargs):
        args, kwargs = AttemptExecution.unwrap_args(args, kwargs)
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
        node._structural_expanded = True
        returned = occurrence_of(result)
        node._construct_return_refs = (returned,) if returned is not None else ()
        node._structural_unsupported_return = returned is None and Gather.contains_dependency(
            result
        )
        if Gather.contains_dependency(result):
            state.returned = result
        return result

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
        future = self.future_for(node)
        arguments = future.arguments if future is not None else {}
        fallback_args = tuple(
            arguments[key] for key in sorted(key for key in arguments if isinstance(key, int))
        )
        fallback_kwargs = {
            key: value for key, value in arguments.items() if not isinstance(key, int)
        }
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
