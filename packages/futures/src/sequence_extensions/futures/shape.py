"""Read-only snapshot of a graph's shape, exported from the facade.

The three names (``Edge``, ``GraphShape``, ``snapshot``) are available both on
this module path and on ``sequence_extensions.futures`` (the package facade).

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
``CycleError``.  Rendering and ``to_dict`` never execute or bind a node.

``Edge(source, target)`` stores the direction used by the scheduler: ``source``
depends on (or returns) ``target``.  ``render`` and ``to_dict`` invert that to
dataflow order (dependency -> dependent) so an argument edge from ``left`` to
its dependency ``base`` renders as ``base -> left`` and a returned inner node
renders as ``inner -> outer``.
"""

import json
from dataclasses import dataclass
from typing import Literal

from ._internal.traversal import Traversal
from .node import GraphFuture

__all__ = [
    "Edge",
    "GraphShape",
    "snapshot",
]


def _function_name(function) -> str:
    """A deterministic display name for a callable, never a memory address."""
    name = getattr(function, "__name__", None)
    if isinstance(name, str) and name:
        return name
    qualname = getattr(function, "__qualname__", None)
    if isinstance(qualname, str) and qualname:
        return qualname
    return type(function).__name__


def _safe_token(value) -> str:
    """Quote and escape a display token when it could break the line layout."""
    text = str(value)
    if (
        text
        and text.isprintable()
        and not any(ch.isspace() or ch in '#"\\' for ch in text)
    ):
        return text
    return json.dumps(text, ensure_ascii=False)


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

    def to_dict(self) -> dict:
        """Return a deterministic, JSON-friendly description of this shape.

        ``roots`` is a list of node indices in root order.  Each node entry has
        ``index``, ``name``, and ``function``.  Edge entries use indices in
        dataflow order: ``source`` is the dependency (``Edge.target``) and
        ``target`` is the dependent (``Edge.source``); ``kind`` is ``declared``
        or ``returned``.
        """
        index_of = {id(node): index for index, node in enumerate(self.nodes)}

        def index(node):
            return index_of[id(node)]

        return {
            "roots": [index(root) for root in self.roots],
            "nodes": [
                {
                    "index": position,
                    "name": str(node.name),
                    "function": _function_name(node.function),
                }
                for position, node in enumerate(self.nodes)
            ],
            "edges": [
                {
                    "source": index(edge.target),
                    "target": index(edge.source),
                    "kind": edge.kind,
                }
                for edge in self.edges
            ],
        }

    def render(self) -> str:
        """Render this shape as deterministic, zero-dependency ASCII text.

        Nodes are listed with their stable post-order index, name, function
        name, and a ``[root]`` marker.  Edges are rendered in dataflow order
        (dependency -> dependent), the inverse of ``Edge(source, target)``
        storage, and carry their ``declared``/``returned`` kind.  Duplicate
        names get a ``#index`` suffix on edge endpoints; names that contain
        whitespace or control characters are quoted and escaped.  Rendering
        never executes or binds anything.
        """
        index_of = {id(node): position for position, node in enumerate(self.nodes)}
        root_ids = {id(root) for root in self.roots}
        name_counts: dict[str, int] = {}
        for node in self.nodes:
            name = str(node.name)
            name_counts[name] = name_counts.get(name, 0) + 1

        def endpoint(node) -> str:
            name = str(node.name)
            token = _safe_token(name)
            if name_counts[name] > 1:
                return f"{token}#{index_of[id(node)]}"
            return token

        lines = ["nodes:"]
        if not self.nodes:
            lines.append("  (none)")
        for position, node in enumerate(self.nodes):
            name_token = _safe_token(node.name)
            function_token = _safe_token(_function_name(node.function))
            marker = " [root]" if id(node) in root_ids else ""
            lines.append(f"  [{position}] {name_token} ({function_token}){marker}")
        lines.append("edges:")
        if not self.edges:
            lines.append("  (none)")
        for edge in self.edges:
            lines.append(
                f"  {endpoint(edge.target)} -> {endpoint(edge.source)} [{edge.kind}]"
            )
        return "\n".join(lines)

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
