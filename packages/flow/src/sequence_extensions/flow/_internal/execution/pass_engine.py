"""Run/resolve pass over native RecursiveFuture occurrences and record groups."""

from __future__ import annotations

import concurrent.futures
import threading
import time

from sequence_extensions.futures import RecursiveFuture

from ..graph import GraphNodes
from ..node_policy import NodePolicy
from ..occurrences import occurrence_of
from .attempt import AttemptExecution, AttemptRecords, AttemptState
from .gather import Gather
from .node_future import NodeFuture
from .outcome import ChildFailure

_EAGER = threading.local()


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
        self._evaluation = None
        self._eager = {}
        executor = getattr(ctx, "executor", None)
        workers = getattr(executor, "max_workers", 16) or 16
        if getattr(executor, "process_workers", None) is not None:
            workers = executor.process_workers
        self._eager_slots = threading.BoundedSemaphore(max(1, int(workers)))
        self._eager_stop = threading.Event()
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
                node._pending_result = None
                node._pending_result_set = False
                if node._has_value and node._provisional:
                    node.clear_value()

    def future_for(self, node):
        with self._lock:
            return self.futures.get(node, node._future if node is not None else None)

    def resolved_for(self, node):
        with self._lock:
            return self.resolved.get(node)

    def on_future_resolved(self, node, status, value, error, origin):
        with self._lock:
            self.resolved[node] = ResolvedOutcome(status, value, error, origin)

    @staticmethod
    def _fallback_outcome(future):
        if isinstance(future, (RecursiveFuture, concurrent.futures.Future)):
            if future.cancelled():
                origin = getattr(future, "failure_origin", None)
                return ResolvedOutcome("cancelled", None, None, origin)
            if not future.done():
                return None
            try:
                value = future.result()
            except BaseException as error:
                return ResolvedOutcome("error", None, error, None)
            if isinstance(value, (RecursiveFuture, concurrent.futures.Future)):
                return ResolvedOutcome("cancelled", None, None, None)
            return ResolvedOutcome("ok", value, None, None)
        return None

    def record_fallback_outcomes(self):
        """Record raw-future outcomes for nodes with no on_resolved callback."""
        with self._lock:
            for node, future in self.futures.items():
                if node in self.resolved:
                    continue
                outcome = Pass._fallback_outcome(future)
                if outcome is not None:
                    self.resolved[node] = outcome

    def run_node_body(self, node, args, kwargs):
        eager = bool(getattr(_EAGER, "active", False))
        if eager and not getattr(_EAGER, "held", False):
            self._eager_slots.acquire()
            _EAGER.held = True
        args, kwargs = AttemptExecution.unwrap_args(args, kwargs)
        states = self.attempt_states_for(node)
        state = AttemptState.new_state(args, kwargs, states)

        def before():
            if node._needs_rebuild:
                self.graph.prune_descendants(node)
                node._needs_rebuild = False

        try:
            result = AttemptExecution.run_body(
                self.ctx,
                node,
                state,
                args,
                kwargs,
                process_worker=False,
                before=before,
            )
        finally:
            if eager and getattr(_EAGER, "held", False):
                self._eager_slots.release()
                _EAGER.held = False
        self.wait_eager_children(node)
        if self.mode == "run":
            return self.convert_result_for_run(node, result, state)
        return result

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
        self.arm_returned_timeout(node, returned, state)
        return returned

    def arm_returned_timeout(self, node, future, state):
        timeout = NodePolicy.effective(node)[0]["timeout"]
        if timeout is None:
            return
        timeout = float(timeout)
        remaining = timeout - (time.perf_counter() - state.clock)

        def done(_settled):
            timer = state.timer
            if timer is not None:
                timer.cancel()

        def fire():
            if future.done():
                return
            state.timed_out = True
            state.timeout_value = timeout
            state.mark_ended()
            try:
                future.cancel()
            except Exception:
                pass
            evaluation = self._evaluation
            if evaluation is not None and not future.done():
                evaluation.cancel()

        if remaining <= 0:
            fire()
            return
        timer = threading.Timer(remaining, fire)
        timer.daemon = True
        state.timer = timer
        try:
            future.add_done_callback(done)
        except Exception:
            pass
        timer.start()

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
    # Eager fire-and-forget submission
    # ------------------------------------------------------------ #
    def start_eager(self, node):
        with self._lock:
            if node in self._eager:
                return None
            if node._kind == "gather" or node.argument_deps():
                return None
            self.register_node(node, sync=True)
            done = threading.Event()
            self._eager[node] = done

            def run():
                _EAGER.active = True
                _EAGER.held = False
                self._eager_slots.acquire()
                _EAGER.held = True
                try:
                    if not (
                        self._eager_stop.is_set() or self.ctx.cancelled.is_set()
                    ):
                        node._future.run()
                except BaseException:
                    pass
                finally:
                    if getattr(_EAGER, "held", False):
                        self._eager_slots.release()
                        _EAGER.held = False
                    _EAGER.active = False
                    done.set()

            thread = threading.Thread(
                target=run,
                name=f"graph-worker-eager-{node.name}",
                daemon=True,
            )
            thread.start()
            return done

    def wait_eager_children(self, node):
        for child in list(getattr(node, "_eager_children", ())):
            done = self._eager.get(child)
            if done is not None:
                done.wait()

    def wait_all_eager(self):
        for done in list(self._eager.values()):
            done.wait()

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
        self._eager_stop.set()
        nodes = list(self.futures)
        root = getattr(self.graph, "_root", None)
        for node in nodes:
            if node is root or (exclude is not None and node is exclude):
                continue
            self.cancel_node(node)
        if root is not None and (exclude is None or root is not exclude):
            self.cancel_node(root)
        for node, done in list(self._eager.items()):
            if exclude is not None and node is exclude:
                continue
            done.set()
        evaluation = self._evaluation
        if evaluation is not None:
            evaluation.cancel()
