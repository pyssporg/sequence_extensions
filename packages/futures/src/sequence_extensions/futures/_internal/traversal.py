"""Post-order dependency walk and the declared dependency graph."""

from ..node import GraphFuture
from .errors import CycleError


class Traversal:
    """Deterministic post-order dependency walk and declared dependency graph."""

    @staticmethod
    def iter_postorder(nodes, deps_of, *, visiting=None):
        """
        Yield the dependency-graph nodes reachable from ``nodes``, post-order.

        Each reachable node is yielded exactly once, after all of its
        dependencies: leaves first, dependents only after the nodes they
        depend on.  ``nodes`` is an iterable of root nodes, walked in order;
        ``deps_of(node)`` returns the iterable of that node's dependencies.
        The order of a node's dependencies is preserved, so for given inputs
        the yield order is deterministic.

        Cycle detection: a node reached again while it is still being visited
        (a DFS back-edge) means the graph is cyclic and a ``ValueError`` is
        raised instead of looping forever; a node already fully yielded is
        not revisited, so diamond joins are emitted once.  ``visiting``
        optionally supplies the set of node ids that count as already in
        progress: a caller can keep a node marked across several calls, and a
        graph that reaches it raises rather than recursing indefinitely.
        """
        if visiting is None:
            visiting = set()
        seen = set()

        def visit(node):
            nid = id(node)
            if nid in visiting:
                raise CycleError("dependency cycle detected")
            if nid in seen:
                return
            visiting.add(nid)
            seen.add(nid)
            try:
                for dep in deps_of(node):
                    yield from visit(dep)
                yield node
            finally:
                visiting.discard(nid)

        for node in nodes:
            yield from visit(node)

    @staticmethod
    def graph_dependencies(node):
        """A node's direct dependencies that are themselves graph nodes."""
        return tuple(dep for dep in node.dependencies if isinstance(dep, GraphFuture))

    @staticmethod
    def reachable_nodes(roots, *, source=None, visiting=None):
        """
        Return the reachable graph nodes rooted at ``roots``, in post-order.

        Only ``GraphFuture`` dependencies are followed; plain futures are leaves
        outside the graph.  ``source`` is the node whose body is chaining a
        returned future: treating it as already in progress catches a returned
        future that depends on its own node.  ``visiting`` optionally supplies the
        caller's in-progress node ids, so a re-entrant walk shares cycle state.
        """
        root_nodes = [roots] if isinstance(roots, GraphFuture) else roots
        if visiting is None:
            visiting = set()
        source_id = id(source) if source is not None else None
        if source_id is not None:
            if source_id in visiting:
                raise CycleError("dependency cycle detected")
            visiting.add(source_id)
        try:
            return list(
                Traversal.iter_postorder(
                    root_nodes, Traversal.graph_dependencies, visiting=visiting
                )
            )
        finally:
            if source_id is not None:
                visiting.discard(source_id)

    @staticmethod
    def dependency_graph(roots):
        """
        Map each reachable node to its direct graph dependencies.

        ``roots`` is a root node or an iterable of root nodes.  The walk is
        :func:`iter_postorder`: every reachable node appears exactly once, after
        its dependencies, with the declared argument order preserved, so the
        mapping is deterministic.  Values are tuples, a snapshot of the mutable
        ``node.dependencies`` list.  Plain ``concurrent.futures.Future``
        dependencies are not graph nodes and are omitted.  This is the declared
        graph only: a future that a node returns from its body is chained at run
        time and is not listed here.

        Raises ``CycleError("dependency cycle detected")`` for a cyclic declared
        graph.
        """
        root_nodes = [roots] if isinstance(roots, GraphFuture) else roots
        order = Traversal.iter_postorder(root_nodes, Traversal.graph_dependencies)
        return {node: Traversal.graph_dependencies(node) for node in order}

    @staticmethod
    def validate(roots, dependencies=None) -> None:
        """Raise ``CycleError`` when the graph reachable from ``roots`` is cyclic.

        With no ``dependencies``, walks the declared ``GraphFuture``
        dependencies of ``roots`` (a single GraphFuture or an iterable of
        roots); plain futures and other values are omitted because they are
        leaves.  With a caller ``dependencies`` callable, walks arbitrary
        nodes using that callable exactly like :func:`iter_postorder` (pass an
        iterable of roots, or a single non-iterable node).  Nothing is
        executed, scheduled, or mutated.
        """
        deps_of = Traversal.graph_dependencies if dependencies is None else dependencies
        if isinstance(roots, GraphFuture):
            root_nodes = [roots]
        elif dependencies is not None and not hasattr(roots, "__iter__"):
            root_nodes = [roots]
        else:
            root_nodes = roots
        for _ in Traversal.iter_postorder(root_nodes, deps_of):
            pass


GraphFuture.iter_postorder = staticmethod(Traversal.iter_postorder)
GraphFuture.dependency_graph = staticmethod(Traversal.dependency_graph)
GraphFuture.validate = staticmethod(Traversal.validate)
