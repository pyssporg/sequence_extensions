"""The execution pass: one resolve or run operation's futures and record groups."""

from __future__ import annotations

import concurrent.futures
import threading
import time

from sequence_extensions.futures import RecursiveFuture

from ..config.context import Context
from ..graph import FlowNode, GraphNodes
from ..node_policy import NodePolicy
from ..params import Params
from .attempt import AttemptExecution, AttemptRecords, AttemptState
from .bridge import _CompletionTracker
from .gather import Gather
from .process import ChildFailure, ProcessChild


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
    """One resolve or run operation's execution state."""

    def __init__(self, ctx, graph, *, mode, process_mode=False):
        self.ctx = ctx
        self.graph = graph
        self.mode = mode
        self.process_mode = bool(process_mode)
        ctx.pass_obj = self
        self.futures = {}  # node -> RecursiveFuture
        self.states = {}  # node -> list of AttemptState
        self.groups = {}  # node -> RecordGroup
        self.final_errors = {}
        self.node_call_args = {}
        self._tracker = _CompletionTracker()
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

    def future_bridge(self, node):
        with self._lock:
            future = self.futures.get(node)
            return self._tracker.register(node, future).completion

    def completion_version(self):
        return self._tracker.version

    def wait_for_completion_change(self, version, timeout=None):
        return self._tracker.wait_for_change(version, timeout)

    def notify_completion_change(self):
        self._tracker.notify()

    def resolve_dependency(self, dep):
        if not isinstance(dep, FlowNode):
            return dep
        if self.mode == "resolve" and dep._has_value and not dep._needs_rebuild:
            return dep._value
        self.ensure_future(dep)
        return self.future_bridge(dep)

    def ensure_future(self, node):
        with self._lock:
            future = self.futures.get(node)
            if future is not None:
                return future
            future = self.build_future(node)
            self.futures[node] = future
            self._tracker.register(node, future)
            return future

    def future_for(self, node):
        with self._lock:
            return self.futures.get(node)

    def completion_for(self, node):
        with self._lock:
            return self._tracker.completion_for(node)

    def submit(self, node, pool):
        """Submit ``node`` to ``pool`` and return its completion Future."""
        with self._lock:
            future = self.ensure_future(node)
            bridge = self._tracker.register(node, future)
            if self.ctx.cancelled.is_set():
                self.cancel_node(node)
                return bridge.completion
            return bridge.submit(pool)

    def cancel_node(self, node):
        future = self.futures.get(node)
        if future is None:
            return
        completion = self.completion_for(node)
        if completion is not None and completion.done():
            return
        if not future.done():
            future.cancel()
        for state in list(self.states.get(node, ())):
            returned = getattr(state, "returned", None)
            if returned is not None and hasattr(returned, "done") and not returned.done():
                try:
                    returned.cancel()
                except Exception:
                    pass
        self._tracker.register(node, future).cancel()

    def cancel_all(self, *, exclude=None, mark_cancelled=True):
        if mark_cancelled:
            self.ctx.cancelled.set()
        for node in list(self.futures):
            if exclude is not None and node is exclude:
                continue
            self.cancel_node(node)
        self._tracker.notify()

    def make_future(self, node, fn, args, kwargs, *, process, timeout, retries, delay):
        future = RecursiveFuture(
            fn,
            *args,
            process=process,
            timeout=timeout,
            retries=retries,
            retry_delay=delay,
            on_attempt=self._on_attempt(node),
            guard=AttemptExecution.deadlock_guard,
            **kwargs,
        )
        future.set_name(node.name)
        return future

    def build_future(self, node):
        ctx = self.ctx
        policy, sources = NodePolicy.effective(node)
        timeout = policy["timeout"]
        retries = int(policy["retries"])
        delay = float(policy["retry_delay_seconds"])
        raw_args, raw_kwargs = Params.build_execution_call(node, self.resolve_dependency)
        self.node_call_args[node] = (raw_args, raw_kwargs)
        if node._kind == "gather":

            def gather_body(*args, **kwargs):
                with Context.execution_scope(
                    ctx=ctx,
                    path=node.path,
                    node=node,
                    attempt=None,
                    process_worker=False,
                    in_body=True,
                ):
                    return AttemptExecution.collect_unwrapped(args[0], *args[1:])

            return self.make_future(
                node,
                gather_body,
                raw_args,
                {},
                process=False,
                timeout=timeout,
                retries=retries,
                delay=delay,
            )
        process = self.process_mode and node is not self.graph._root
        if process:
            header = {
                "node_fn": node._function,
                "run_id": ctx.run_id,
                "run_name": ctx.node_name,
                "summary": bool(ctx.runlog is not None and ctx.runlog.summary),
                "name": node.name,
                "path": list(node.path),
                "instance": node.instance,
                "parent_attempt": node._parent_attempt,
                "policy": {
                    "retries": retries,
                    "retry_delay_seconds": delay,
                    "timeout": None if timeout is None else float(timeout),
                    "save_payloads": bool(policy["save_payloads"]),
                },
                "policy_sources": dict(sources),
                "dependencies": [
                    {"name": d.name, "path": list(d.path), "instance": d.instance}
                    for d in AttemptRecords.dependency_identities_for_log(node)
                ],
            }
            return self.make_future(
                node,
                ProcessChild.run_child_attempt,
                (header, *raw_args),
                raw_kwargs,
                process=True,
                timeout=timeout,
                retries=retries,
                delay=delay,
            )
        states = self.attempt_states_for(node)

        def before():
            if node._needs_rebuild:
                self.graph.prune_descendants(node)
                node._needs_rebuild = False

        def body(*args, **kwargs):
            args, kwargs = AttemptExecution.unwrap_args(args, kwargs)
            state = AttemptState.new_state(args, kwargs, states)
            result = AttemptExecution.run_body(
                ctx,
                node,
                state,
                args,
                kwargs,
                process_worker=False,
                before=before,
            )
            if self.mode == "run":
                return self.convert_result_for_run(node, result, state)
            return result

        return self.make_future(
            node,
            body,
            raw_args,
            raw_kwargs,
            process=False,
            timeout=timeout,
            retries=retries,
            delay=delay,
        )

    def convert_result_for_run(self, node, result, state):
        refs = []
        GraphNodes.flatten_nodes(result, refs)
        node._return_refs = refs
        if isinstance(result, FlowNode):
            self.ensure_future(result)
            returned = self.future_bridge(result)
        elif isinstance(result, (RecursiveFuture, concurrent.futures.Future)):
            returned = result
        elif Gather.contains_dependency(result):
            deps = []
            template = Gather.scan_template(result, deps)
            dep_futures = []
            for dep in deps:
                if isinstance(dep, FlowNode):
                    self.ensure_future(dep)
                    dep_futures.append(self.future_bridge(dep))
                else:
                    dep_futures.append(dep)
            returned = RecursiveFuture(
                AttemptExecution.collect_unwrapped, template, *dep_futures, process=False
            )
        else:
            return result
        state.returned = returned
        self.arm_returned_timeout(node, returned, state)
        return returned

    def arm_returned_timeout(self, node, future, state):
        # RecursiveFuture bounds one body attempt; a returned future needs its own budget.
        timeout = NodePolicy.effective(node)[0]["timeout"]
        if timeout is None:
            return
        timeout = float(timeout)
        remaining = timeout - (time.perf_counter() - state.clock)
        completion = self.completion_for(node)
        observed = completion if completion is not None else future

        def done(_settled_future):
            timer = state.timer
            if timer is not None:
                timer.cancel()

        def fire():
            if observed.done():
                return
            state.timed_out = True
            state.timeout_value = timeout
            state.mark_ended()
            changed = False
            if not future.done():
                changed = bool(future.cancel()) or changed
            if completion is not None and not completion.done():
                changed = bool(completion.cancel()) or changed
            if changed:
                self._tracker.notify()

        if remaining <= 0:
            fire()
            return
        timer = threading.Timer(remaining, fire)
        timer.daemon = True
        state.timer = timer
        try:
            observed.add_done_callback(done)
        except Exception:
            pass
        timer.start()

    def _on_attempt(self, node):
        def callback(attempt, status, error, duration):
            if self.mode != "run" or node._kind == "gather":
                return
            self.record_attempt(node, attempt, status, error, duration)

        return callback

    def state_for(self, node, attempt):
        states = self.states.get(node)
        if states and 0 < attempt <= len(states):
            return states[attempt - 1]
        return None

    def record_attempt(self, node, attempt, status, error, duration):
        group = self.record_group(node)
        state = self.state_for(node, attempt)
        process_child = self.process_mode and node is not self.graph._root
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
