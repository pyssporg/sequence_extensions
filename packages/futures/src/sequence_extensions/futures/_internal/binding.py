"""Graph binding: claim reachable nodes for one pool and wire their scheduling."""

from functools import partial

from ..node import GraphFuture
from .arguments import Arguments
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
            epoch = node._epoch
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
                        lambda _f, p=pool, n=node, d=dispatch, e=epoch: (
                            PoolBinding.on_dep_done(p, n, dispatch=d, epoch=e)
                        )
                    )
                return
        PoolBinding.submit_node(pool, node, dispatch=dispatch, epoch=epoch)

    @staticmethod
    def on_dep_done(pool, node: GraphFuture, *, dispatch=True, epoch=None) -> None:
        """Level-triggered: re-check all dependencies; submit once every one is done."""
        with node._lock:
            if epoch is not None and epoch != node._epoch:
                return
            if node._queued:
                return
            if not all(GraphFuture.dependency_future(d).done() for d in node.dependencies):
                return
        PoolBinding.submit_node(pool, node, dispatch=dispatch, epoch=epoch)

    @staticmethod
    def submit_node(pool, node: GraphFuture, *, dispatch=True, epoch=None) -> None:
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
            if epoch is not None and epoch != node._epoch:
                return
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
    def override_node(pool, node: GraphFuture, named) -> None:
        """Apply a post-bind named override and invalidate the dependent path.

        Runs under the pool's bind lock so it is serialized with binding and
        other overrides.  Only pool-owned nodes are traversed, following both
        declared dependency edges and returned-future edges.  Every invalidated
        node is checked for in-flight state before any mutation and then reset;
        the target's merged arguments and recomputed dependencies are installed
        after the reset so the next bind re-wires and re-runs the path.
        """
        if not all(
            hasattr(pool, attr)
            for attr in ("_bind_lock", "_nodes", "_node_ids", "_attached_dep_ids")
        ):
            raise RuntimeError("GraphFuture is bound to an unknown pool state")
        with pool._bind_lock:
            if id(node) not in pool._node_ids:
                raise RuntimeError("GraphFuture is not tracked by its bound GraphPool")
            owned = [candidate for candidate in pool._nodes if candidate._bound_pool is pool]
            owned_by_id = {id(candidate): candidate for candidate in owned}
            if id(node) not in owned_by_id:
                raise RuntimeError("GraphFuture is not tracked by its bound GraphPool")

            dependents = {node_id: [] for node_id in owned_by_id}
            for candidate in owned:
                with candidate._lock:
                    dependencies = tuple(candidate.dependencies)
                    returned = candidate._returned_future
                for dependency in dependencies:
                    if isinstance(dependency, GraphFuture) and id(dependency) in owned_by_id:
                        dependents[id(dependency)].append(candidate)
                if isinstance(returned, GraphFuture) and id(returned) in owned_by_id:
                    dependents[id(returned)].append(candidate)

            invalidated = []
            seen = set()
            queue = [node]
            while queue:
                current = queue.pop(0)
                current_id = id(current)
                if current_id in seen:
                    continue
                seen.add(current_id)
                invalidated.append(current)
                for dependent in dependents.get(current_id, ()):
                    if id(dependent) not in seen:
                        queue.append(dependent)

            ordered = sorted(invalidated, key=id)
            for candidate in ordered:
                candidate._lock.acquire()
            try:
                for candidate in ordered:
                    if candidate._started and not candidate.future.done():
                        raise RuntimeError(
                            f"cannot override {candidate.name!r}: node is in-flight "
                            "(started and not settled)"
                        )
                merged = Arguments.merge_named(node.function, node.arguments, named)
                dependencies = Arguments.dependencies_of(
                    merged, GraphFuture.is_dependency
                )
                for candidate in ordered:
                    candidate._reset_evaluation_state()
                    pool._attached_dep_ids.pop(id(candidate), None)
                # Bypass the post-bind freeze: this controlled mutation is
                # paired with the invalidation of every dependent above.
                object.__setattr__(node, "arguments", merged)
                object.__setattr__(node, "dependencies", dependencies)
            finally:
                for candidate in reversed(ordered):
                    candidate._lock.release()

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
