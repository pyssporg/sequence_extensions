"""Pool-side resolution of node results and returned future chains.

A node's raw ``future`` settles with exactly what its body returned.  A pool
evaluation additionally resolves returned ``GraphFuture`` / plain
``concurrent.futures.Future`` chains to the final non-future outcome.  This
module owns that second, per-evaluation outcome and its cycle guards.
"""

import concurrent.futures
from functools import partial

from .errors import CycleError
from .settlement import Settlement


class ResolutionState:
    """One node or plain-future resolution branch for a pool evaluation."""

    def __init__(self, pool, key, root_future, *, node=None, epoch=None):
        self.pool = pool
        self.key = key
        self.root_future = root_future
        self.node = node
        self.epoch = epoch
        self.resolved = concurrent.futures.Future()
        self.started = False


class Resolution:
    """Resolve returned futures event-driven, without occupying a worker."""

    @staticmethod
    def node_key(node, epoch) -> tuple:
        return ("node", id(node), epoch)

    @staticmethod
    def plain_key(future) -> tuple:
        return ("future", id(future))

    @staticmethod
    def ensure_node_state(pool, node, *, epoch=None, start=False):
        """Return (creating if needed) the node's current-epoch state."""
        with node._lock:
            if epoch is None:
                epoch = node._epoch
            if epoch != node._epoch:
                return None
            state = node._resolution
            if state is None or state.epoch != epoch:
                state = ResolutionState(
                    pool,
                    Resolution.node_key(node, epoch),
                    node.future,
                    node=node,
                    epoch=epoch,
                )
                node._resolution = state
            return Resolution.start_state(state) if start else state

    @staticmethod
    def ensure_plain_state(pool, future, *, start=False):
        """Return (creating if needed) the pool's state for a plain future."""
        with pool._schedule_lock:
            state = pool._plain_resolutions.get(id(future))
            if state is None or state.root_future is not future:
                state = ResolutionState(pool, Resolution.plain_key(future), future)
                pool._plain_resolutions[id(future)] = state
            return Resolution.start_state(state) if start else state

    @staticmethod
    def start_state(state):
        """Attach the root done-callback once and return the resolved future."""
        if state is None:
            return None
        do_start = False
        with state.pool._schedule_lock:
            if not state.started:
                state.started = True
                do_start = True
        if do_start:
            state.root_future.add_done_callback(
                partial(Resolution.on_root_done, state)
            )
        return state.resolved

    @staticmethod
    def on_root_done(state, _root_future) -> None:
        """Follow the root future's exact outcome into the resolved future."""
        if state.resolved.done():
            Resolution.cleanup(state)
            return
        try:
            if state.root_future.cancelled():
                Resolution.finish_cancelled(state)
                return
            exc = state.root_future.exception()
            if exc is not None:
                Resolution.finish_exception(state, exc)
                return
            value = state.root_future.result()
        except BaseException as exc:
            Resolution.finish_exception(state, exc)
            return
        visited = {
            state.key,
            Resolution.plain_key(state.root_future),
        }
        Resolution.resolve_value(state, value, visited)

    @staticmethod
    def resolve_value(state, value, visited) -> None:
        """Resolve one value recursively until it is no longer a future."""
        from ..node import GraphFuture

        if state.resolved.done():
            Resolution.cleanup(state)
            return
        if isinstance(value, GraphFuture):
            Resolution.follow_graph_future(state, value, visited)
        elif isinstance(value, concurrent.futures.Future):
            Resolution.follow_plain_future(state, value, visited)
        else:
            Resolution.finish_result(state, value)

    @staticmethod
    def follow_graph_future(state, target_node, visited) -> None:
        """Evaluate a returned GraphFuture in the same pool and follow it."""
        from .scheduling import PoolScheduling

        with target_node._lock:
            target_epoch = target_node._epoch
        target_key = Resolution.node_key(target_node, target_epoch)
        if target_key in visited:
            Resolution.finish_exception(state, CycleError("dependency cycle detected"))
            return
        target_state = Resolution.ensure_node_state(
            state.pool, target_node, epoch=target_epoch, start=False
        )
        if target_state is None:
            Resolution.finish_exception(state, CycleError("dependency cycle detected"))
            return
        if not Resolution.add_wait(state, target_state):
            Resolution.finish_exception(state, CycleError("dependency cycle detected"))
            return
        try:
            PoolScheduling.schedule_from_node(
                state.pool, target_node, source=state.node
            )
        except BaseException as exc:
            Resolution.remove_wait(state, target_state.key)
            Resolution.finish_exception(state, exc)
            return
        if state.resolved.done():
            Resolution.remove_wait(state, target_state.key)
            return
        Resolution.start_state(target_state)

        def on_target_done(_target_future, *, state=state, target_state=target_state,
                           visited=visited):
            Resolution.remove_wait(state, target_state.key)
            if state.resolved.done():
                return
            if target_state.resolved.cancelled():
                Resolution.finish_cancelled(state)
                return
            try:
                exc = target_state.resolved.exception()
                if exc is not None:
                    Resolution.finish_exception(state, exc)
                    return
                value = target_state.resolved.result()
            except BaseException as exc:
                Resolution.finish_exception(state, exc)
                return
            Resolution.resolve_value(state, value, visited | {target_state.key})

        target_state.resolved.add_done_callback(on_target_done)

    @staticmethod
    def follow_plain_future(state, future, visited) -> None:
        """Join a plain future chain for value/failure only."""
        key = Resolution.plain_key(future)
        if key in visited:
            Resolution.finish_exception(state, CycleError("dependency cycle detected"))
            return
        next_visited = visited | {key}

        def on_done(_future, *, state=state, future=future, visited=next_visited):
            if state.resolved.done():
                return
            if future.cancelled():
                Resolution.finish_cancelled(state)
                return
            try:
                exc = future.exception()
                if exc is not None:
                    Resolution.finish_exception(state, exc)
                    return
                value = future.result()
            except BaseException as exc:
                Resolution.finish_exception(state, exc)
                return
            Resolution.resolve_value(state, value, visited)

        future.add_done_callback(on_done)

    @staticmethod
    def add_wait(source_state, target_state) -> bool:
        """Record that ``source`` waits on ``target``; return False on a cycle."""
        with source_state.pool._schedule_lock:
            waits = source_state.pool._resolution_waits
            if Resolution._reaches_locked(
                waits, target_state.key, source_state.key
            ):
                return False
            waits.setdefault(source_state.key, set()).add(target_state.key)
            return True

    @staticmethod
    def remove_wait(source_state, target_key) -> None:
        with source_state.pool._schedule_lock:
            waits = source_state.pool._resolution_waits
            targets = waits.get(source_state.key)
            if targets is None:
                return
            targets.discard(target_key)
            if not targets:
                waits.pop(source_state.key, None)

    @staticmethod
    def _reaches_locked(waits, start_key, goal_key) -> bool:
        if start_key == goal_key:
            return True
        stack = [start_key]
        seen = set()
        while stack:
            key = stack.pop()
            if key == goal_key:
                return True
            if key in seen:
                continue
            seen.add(key)
            stack.extend(waits.get(key, ()))
        return False

    @staticmethod
    def cleanup(state) -> None:
        """Drop this branch's outgoing wait edges once it settles."""
        with state.pool._schedule_lock:
            state.pool._resolution_waits.pop(state.key, None)

    @staticmethod
    def finish_result(state, value) -> None:
        if state.resolved.done():
            Resolution.cleanup(state)
            return
        Settlement.settle_result(state.resolved, value)
        Resolution.cleanup(state)

    @staticmethod
    def finish_exception(state, exc) -> None:
        if state.resolved.done():
            Resolution.cleanup(state)
            return
        Settlement.settle_exception(state.resolved, exc)
        Resolution.cleanup(state)

    @staticmethod
    def finish_cancelled(state) -> None:
        if state.resolved.done():
            Resolution.cleanup(state)
            return
        Settlement.finish_cancelled(state.resolved)
        Resolution.cleanup(state)

    @staticmethod
    def cancel_state(state) -> None:
        if state is None:
            return
        Resolution.finish_cancelled(state)

    @staticmethod
    def any_failed_or_cancelled(dep_states) -> bool:
        for state in dep_states:
            future = state.resolved
            if future.cancelled():
                return True
            if future.done() and future.exception() is not None:
                return True
        return False

    @staticmethod
    def materialize_node_dependency(dep):
        """Return a GraphFuture dependency's pool-resolved value in a pool."""
        with dep._lock:
            state = dep._resolution
            epoch = dep._epoch
            raw = dep.future
        if state is not None and state.epoch == epoch and state.resolved.done():
            return state.resolved.result()
        return raw.result()

    @staticmethod
    def materialize_plain_dependency(pool, future):
        """Return a plain future dependency's recursively resolved value."""
        state = pool._plain_resolutions.get(id(future))
        if state is not None and state.root_future is future and state.resolved.done():
            return state.resolved.result()
        return future.result()
