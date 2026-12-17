"""Graph scheduling: evaluate reachable nodes lazily from current revision state."""

from functools import partial

from ..node import GraphFuture
from .errors import CycleError
from .traversal import Traversal


class PoolScheduling:
    """Schedule graph evaluation from node revisions and dependency epochs."""

    @staticmethod
    def submit(pool, graph_future: GraphFuture) -> None:
        """Start or join evaluation of the graph rooted at ``graph_future``."""
        with pool._schedule_lock:
            if pool._shutdown:
                visited = Traversal.reachable_nodes(graph_future, visiting=set())
                for node in visited:
                    PoolScheduling._cancel_node(node)
                return
            Traversal.reachable_nodes(graph_future, visiting=set())
            pool.ensure_executor()
            PoolScheduling._walk(pool, graph_future, visiting=set(), seen=set())

    @staticmethod
    def schedule_from_node(pool, node: GraphFuture, *, source=None) -> None:
        """Re-run scheduling from ``node`` (used by dependency callbacks)."""
        with pool._schedule_lock:
            if pool._shutdown:
                PoolScheduling._cancel_node(node)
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
    def on_dep_done(pool, node: GraphFuture, _dep_future=None, *, epoch) -> None:
        """Re-run scheduling from ``node`` when a pending dependency settles."""
        with node._lock:
            if epoch != node._epoch:
                return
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
    def _ensure(pool, node: GraphFuture) -> None:
        """Bring one node's evaluation state to the current revision."""
        callbacks = []
        future_to_cancel = None
        with node._lock:
            if node.future.done() and node._is_current_locked():
                return
            if node._started and not node.future.done():
                return
            if node._queued and not node.future.done():
                if (
                    node._evaluated_revision == node._revision
                    and node._evaluated_dependencies == node._dependency_signatures()
                ):
                    return
                node._reset_evaluation_state()
                pool._attached_dep_ids.pop(id(node), None)
            elif node.future.done():
                node._reset_evaluation_state()
                pool._attached_dep_ids.pop(id(node), None)

            node._evaluation_requested = True
            deps = list(node.dependencies)
            epoch = node._epoch
            pending = [
                dep for dep in deps if not GraphFuture.dependency_future(dep).done()
            ]
            if pending:
                attached = pool._attached_dep_ids.setdefault(id(node), set())
                for dep in pending:
                    dep_future = GraphFuture.dependency_future(dep)
                    key = (epoch, id(dep), id(dep_future))
                    if key in attached:
                        continue
                    attached.add(key)
                    callbacks.append(
                        (
                            dep_future,
                            partial(PoolScheduling.on_dep_done, pool, node, epoch=epoch),
                        )
                    )
            else:
                node._evaluated_revision = node._revision
                node._evaluated_dependencies = node._dependency_signatures()
                node._queued = True
                node._scheduled_revision = node._revision
                if node.dependency_failed_or_cancelled():
                    future_to_cancel = node.future
                else:
                    pool.schedule_node(node)
        for dep_future, callback in callbacks:
            dep_future.add_done_callback(callback)
        if future_to_cancel is not None:
            future_to_cancel.cancel()

    @staticmethod
    def _cancel_node(node: GraphFuture) -> None:
        """Cancel a node's pending evaluation and drop any transient chain handler."""
        with node._lock:
            future = node.future
            started = node._started
        if not future.done():
            future.cancel()
        if not started:
            with node._lock:
                if node.future is future and not node._started:
                    node._chain_handler = None
