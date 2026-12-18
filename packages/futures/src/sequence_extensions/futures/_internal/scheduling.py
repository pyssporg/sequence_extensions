"""Graph scheduling: evaluate reachable nodes lazily from current revision state."""

import concurrent.futures
from functools import partial

from ..node import GraphFuture
from .errors import CycleError
from .resolution import Resolution
from .traversal import Traversal


class PoolScheduling:
    """Schedule graph evaluation from node revisions and dependency epochs."""

    @staticmethod
    def submit(pool, graph_future: GraphFuture):
        """Start or join evaluation of ``graph_future``; return its resolved future."""
        with pool._schedule_lock:
            if pool._shutdown:
                root_state = Resolution.ensure_node_state(
                    pool, graph_future, start=False
                )
                visited = Traversal.reachable_nodes(graph_future, visiting=set())
                for node in visited:
                    PoolScheduling._cancel_node(pool, node)
                return root_state.resolved if root_state is not None else graph_future.future
            Traversal.reachable_nodes(graph_future, visiting=set())
            pool.ensure_executor()
            PoolScheduling._walk(pool, graph_future, visiting=set(), seen=set())
            root_state = Resolution.ensure_node_state(
                pool, graph_future, start=False
            )
            if root_state is None:
                return graph_future.future
            Resolution.start_state(root_state)
            return root_state.resolved

    @staticmethod
    def schedule_from_node(pool, node: GraphFuture, *, source=None) -> None:
        """Re-run scheduling from ``node`` (used by dependency and resolution callbacks)."""
        with pool._schedule_lock:
            if pool._shutdown:
                PoolScheduling._cancel_node(pool, node)
                return
            visiting = set()
            if source is not None:
                visiting.add(id(source))
            Traversal.reachable_nodes(node, source=source, visiting=set())
            pool.ensure_executor()
            PoolScheduling._walk(pool, node, visiting=visiting, seen=set())

    @staticmethod
    def chain_returned(pool, source: GraphFuture, returned: GraphFuture) -> None:
        """Start the graph returned by ``source``'s body in the same pool."""
        PoolScheduling.schedule_from_node(pool, returned, source=source)

    @staticmethod
    def on_dep_done(
        pool, node: GraphFuture, _dep_future=None, *, epoch, dep_key=None
    ) -> None:
        """Re-run scheduling from ``node`` when a dependency resolution settles."""
        with node._lock:
            if epoch != node._epoch:
                return
        if dep_key is not None:
            state = Resolution.ensure_node_state(pool, node, start=False)
            if state is not None and state.epoch == epoch:
                Resolution.remove_wait(state, dep_key)
        PoolScheduling.schedule_from_node(pool, node)

    @staticmethod
    def _walk(pool, node: GraphFuture, *, visiting, seen) -> None:
        """Visit declared GraphFuture dependencies post-order, then ensure ``node``."""
        nid = id(node)
        if nid in visiting:
            raise CycleError("dependency cycle detected")
        if nid in seen:
            return
        visiting.add(nid)
        try:
            with node._lock:
                deps = list(node.dependencies)
            for dep in deps:
                if isinstance(dep, GraphFuture):
                    PoolScheduling._walk(pool, dep, visiting=visiting, seen=seen)
            PoolScheduling._ensure(pool, node)
        finally:
            visiting.discard(nid)
        seen.add(nid)

    @staticmethod
    def _dependency_state(pool, dep):
        """Resolution state for one dependency (GraphFuture or plain Future)."""
        if isinstance(dep, GraphFuture):
            return Resolution.ensure_node_state(pool, dep, start=False)
        if isinstance(dep, concurrent.futures.Future):
            return Resolution.ensure_plain_state(pool, dep, start=False)
        return None

    @staticmethod
    def _ensure(pool, node: GraphFuture) -> None:
        """Bring one node's evaluation state to the current revision."""
        state = Resolution.ensure_node_state(pool, node, start=False)
        if state is None:
            return

        reset = False
        fast = False
        fast_start = False
        with node._lock:
            if state.epoch != node._epoch:
                return
            if node.future.done() and node._is_current_locked():
                fast = True
                fast_start = True
            elif node._started and not node.future.done():
                fast = True
                fast_start = True
            elif node._queued and not node.future.done():
                if (
                    node._evaluated_revision == node._revision
                    and node._evaluated_dependencies == node._dependency_signatures()
                ):
                    fast = True
                else:
                    node._reset_evaluation_state()
                    pool._attached_dep_ids.pop(id(node), None)
                    reset = True
            elif node.future.done():
                node._reset_evaluation_state()
                pool._attached_dep_ids.pop(id(node), None)
                reset = True
            else:
                deps = list(node.dependencies)
                epoch = node._epoch
        if reset:
            PoolScheduling._ensure(pool, node)
            return
        if fast:
            if fast_start:
                Resolution.start_state(state)
            return

        # Prepare dependency resolution states and wait edges before deciding.
        dep_states = []
        for dep in deps:
            dep_state = PoolScheduling._dependency_state(pool, dep)
            if dep_state is None:
                continue
            if not dep_state.resolved.done() and not Resolution.add_wait(state, dep_state):
                with node._lock:
                    if state.epoch != node._epoch:
                        return
                    node._evaluation_requested = True
                node.settle_exception(CycleError("dependency cycle detected"), epoch=epoch)
                Resolution.start_state(state)
                return
            dep_states.append(dep_state)
        for dep_state in dep_states:
            Resolution.start_state(dep_state)

        callbacks = []
        future_to_cancel = None
        schedule = False
        with node._lock:
            if state.epoch != node._epoch:
                return
            if node.future.done() or node._started or node._queued:
                Resolution.start_state(state)
                return
            node._evaluation_requested = True
            pending = [dep_state for dep_state in dep_states if not dep_state.resolved.done()]
            if pending:
                attached = pool._attached_dep_ids.setdefault(id(node), set())
                for dep_state in pending:
                    key = (epoch, dep_state.key)
                    if key in attached:
                        continue
                    attached.add(key)
                    callbacks.append(
                        (
                            dep_state.resolved,
                            partial(
                                PoolScheduling.on_dep_done,
                                pool,
                                node,
                                epoch=epoch,
                                dep_key=dep_state.key,
                            ),
                        )
                    )
            else:
                node._evaluated_revision = node._revision
                node._evaluated_dependencies = node._dependency_signatures()
                node._queued = True
                node._scheduled_revision = node._revision
                if Resolution.any_failed_or_cancelled(dep_states):
                    future_to_cancel = node.future
                else:
                    schedule = True
        for dep_future, callback in callbacks:
            dep_future.add_done_callback(callback)
        if future_to_cancel is not None:
            future_to_cancel.cancel()
            Resolution.cancel_state(state)
        if schedule:
            pool.schedule_node(node)

    @staticmethod
    def _cancel_node(pool, node: GraphFuture) -> None:
        """Cancel a node's pending evaluation and its pool-resolved outcome."""
        state = Resolution.ensure_node_state(pool, node, start=False)
        with node._lock:
            future = node.future
            started = node._started
        if not future.done():
            future.cancel()
        Resolution.cancel_state(state)
        if not started:
            with node._lock:
                if node.future is future and not node._started:
                    node._chain_handler = None
                    node._evaluation_pool = None
