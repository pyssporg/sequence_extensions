"""Graph binding: claim reachable nodes for one pool and wire their scheduling."""

from functools import partial

from ..node import GraphFuture
from .errors import AlreadyBoundError
from .traversal import Traversal


class PoolBinding:
    """Claim reachable nodes for one pool and wire their scheduling."""

    @staticmethod
    def wire_node(pool, node: GraphFuture, *, dispatch=True) -> None:
        """Claim ``node`` for ``pool`` and queue it once its dependencies finish.

        A node belongs to exactly one pool.  Ownership is checked and claimed
        under the node lock, so two pools binding the same node concurrently
        cannot both win; the loser raises ``AlreadyBoundError``.

        Attaches exactly one done-callback to each still-pending dependency;
        scheduling is level-triggered via ``on_dep_done`` so callbacks are
        never re-attached (no re-entrant recursion).  If there are no pending
        dependencies (including the zero-dependency case), submit immediately.
        ``dispatch`` is threaded through the whole chain, so a claim-only bind
        never schedules the node later from a dependency callback.
        """
        with node._lock:
            if node._bound_pool is not None and node._bound_pool is not pool:
                raise AlreadyBoundError("GraphFuture is already bound to another GraphPool")
            if node._bound_pool is None:
                node._bound_pool = pool
            node.set_chain_handler(partial(PoolBinding.bind_returned, pool))
            if node._queued:
                return
            pending = [
                d for d in node.dependencies if not GraphFuture.dependency_future(d).done()
            ]
            if pending:
                attached = pool._attached_dep_ids.setdefault(id(node), set())
                for dep in pending:
                    dep_id = id(dep)
                    if dep_id in attached:
                        continue
                    attached.add(dep_id)
                    GraphFuture.dependency_future(dep).add_done_callback(
                        lambda _f, p=pool, n=node, d=dispatch: PoolBinding.on_dep_done(
                            p, n, dispatch=d
                        )
                    )
                return
        PoolBinding.submit_node(pool, node, dispatch=dispatch)

    @staticmethod
    def on_dep_done(pool, node: GraphFuture, *, dispatch=True) -> None:
        """Level-triggered: re-check all dependencies; submit once every one is done."""
        with node._lock:
            if node._queued:
                return
            if not all(GraphFuture.dependency_future(d).done() for d in node.dependencies):
                return
        PoolBinding.submit_node(pool, node, dispatch=dispatch)

    @staticmethod
    def submit_node(pool, node: GraphFuture, *, dispatch=True) -> None:
        """Submit ``node`` unless a dependency failed or was cancelled.

        A node that depends on a failure is not submitted: its own future is
        settled as cancelled, so its body never runs and no exception is
        borrowed.  Lock-guarded and idempotent via ``queued``.  With
        ``dispatch=False`` the node is left unscheduled and still schedulable
        by a later dispatch-enabled bind.
        """
        if not dispatch:
            return
        with node._lock:
            if node._queued:
                return
            node._queued = True
            if node.future.cancelled():
                return
            if node.dependency_failed_or_cancelled():
                node.future.cancel()
                return
        pool.schedule_node(node)

    @staticmethod
    def bind_returned(pool, source: GraphFuture, returned: GraphFuture) -> None:
        """Bind a ``GraphFuture`` returned by ``source``'s body into ``pool``."""
        PoolBinding.bind_graph(pool, returned, source=source)

    @staticmethod
    def bind_graph(pool, graph_future: GraphFuture, *, source=None, dispatch: bool = True) -> None:
        """
        Walk the dependency graph (post-order) and wire every node.

        Cycle detection: a node seen again while still being visited (a DFS
        back-edge) means the graph is cyclic, and a ValueError is raised
        instead of deadlocking forever in ``result()``.  ``source`` is the
        node whose body is chaining ``graph_future``; keeping it in the visit set
        catches a node that returns itself.

        All binds on one pool are serialized.  Without this, concurrent
        binds would corrupt the shared ``_visiting`` set (false cycles) and
        append nodes without a common ordering.  A shut-down pool still
        wires nodes so their futures settle as cancelled; it just cannot
        create a new executor.  With ``dispatch=False`` the walk, ownership
        claim, and ``_nodes`` recording stay identical, but no executor is
        created and no node is submitted or cancelled as a straggler.
        """
        with pool._bind_lock:
            if dispatch:
                pool.ensure_executor()
            visited_nodes = Traversal.reachable_nodes(
                graph_future, source=source, visiting=pool._visiting
            )
            for node in visited_nodes:
                # ``wire_node`` claims the node for this pool under its lock
                # and raises AlreadyBoundError when another pool owns it.
                pool.wire_node(node, dispatch=dispatch)
                nid = id(node)
                if nid not in pool._node_ids:
                    pool._node_ids.add(nid)
                    pool._nodes.append(node)
            if dispatch and pool._shutdown:
                for node in visited_nodes:
                    if not node.future.done():
                        node.future.cancel()
