"""Post-order dependency walk and the declared dependency graph."""

from ._errors import CycleError
from ._node import GraphFuture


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


def _graph_dependencies(node):
    """A node's direct dependencies that are themselves graph nodes."""
    return tuple(dep for dep in node.dependencies if isinstance(dep, GraphFuture))


def dependency_graph(futures):
    """
    Map each reachable node to its direct graph dependencies.

    ``futures`` is a root node or an iterable of root nodes.  The walk is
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
    roots = [futures] if isinstance(futures, GraphFuture) else futures
    order = iter_postorder(roots, _graph_dependencies)
    return {node: _graph_dependencies(node) for node in order}


GraphFuture.iter_postorder = staticmethod(iter_postorder)
GraphFuture.dependency_graph = staticmethod(dependency_graph)
