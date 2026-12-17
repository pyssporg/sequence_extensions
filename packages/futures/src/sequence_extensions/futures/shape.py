"""Read-only snapshot of a graph's shape; off the facade.

This module is a secondary module path (like ``mechanics``): it is importable
as ``sequence_extensions.futures.shape`` but is deliberately not exported from
``sequence_extensions.futures.__all__``.

A snapshot reports the graph at the moment it is taken:

- ``declared`` edges are the argument dependencies passed to a node's
  constructor and never change after the node is bound (they are read-only).
- ``returned`` edges are recorded when a body returns another
  ``GraphFuture``; they are invisible to a snapshot taken before that node's
  body ran.  Plain ``concurrent.futures.Future`` values are not graph nodes
  and never appear, matching ``dependency_graph``.

The snapshot is deterministic: nodes are in post-order (leaves first, declared
argument order, diamonds once), and edges follow node order, declared edges
before the returned edge of the same node.  A cyclic graph raises
``CycleError``.
"""

from dataclasses import dataclass
from typing import Literal

from ._internal.traversal import Traversal
from .node import GraphFuture

__all__ = [
    "Edge",
    "GraphShape",
    "snapshot",
]


@dataclass(frozen=True)
class Edge:
    """One edge from ``source`` to ``target``.

    ``source`` depends on (or returns) ``target``.  ``kind`` is ``declared``
    for an argument dependency the node was constructed with, or ``returned``
    for a body-returned ``GraphFuture`` chained onto the node at run time.
    """

    source: GraphFuture
    target: GraphFuture
    kind: Literal["declared", "returned"]


@dataclass(frozen=True)
class GraphShape:
    """A deterministic, read-only snapshot of a graph's declared and runtime shape."""

    roots: tuple[GraphFuture, ...]
    nodes: tuple[GraphFuture, ...]
    edges: tuple[Edge, ...]

    @property
    def dependents(self) -> dict[GraphFuture, tuple[GraphFuture, ...]]:
        """Map each dependency and returned target to its dependents, in edge order."""
        dependents: dict[GraphFuture, list[GraphFuture]] = {}
        for edge in self.edges:
            dependents.setdefault(edge.target, []).append(edge.source)
        return {target: tuple(sources) for target, sources in dependents.items()}

    @staticmethod
    def _successors(node: GraphFuture):
        returned = node._returned_future
        if returned is None:
            return Traversal.graph_dependencies(node)
        return Traversal.graph_dependencies(node) + (returned,)

    @staticmethod
    def snapshot(roots) -> "GraphShape":
        """
        Return the shape of the graph rooted at ``roots``.

        ``roots`` is a single ``GraphFuture`` or an iterable of root nodes, walked
        in order.  Raises ``CycleError`` on a cyclic graph.
        """
        root_nodes = (roots,) if isinstance(roots, GraphFuture) else tuple(roots)
        nodes = tuple(Traversal.iter_postorder(root_nodes, GraphShape._successors))
        edges = []
        for node in nodes:
            for dep in Traversal.graph_dependencies(node):
                edges.append(Edge(node, dep, "declared"))
            returned = node._returned_future
            if returned is not None:
                edges.append(Edge(node, returned, "returned"))
        return GraphShape(root_nodes, nodes, tuple(edges))


snapshot = GraphShape.snapshot
