"""The read-only graph surface: traversal, shape, validation, failure origin."""

import json
from dataclasses import dataclass
from typing import Literal

from ._internal.errors import CycleError
from .recursive_future import RecursiveFuture

__all__ = [
    "CycleError",
    "Edge",
    "FailureOrigin",
    "GraphShape",
    "RecursiveGraph",
    "dependency_graph",
    "iter_postorder",
    "snapshot",
    "validate",
]


def _as_roots(roots, dependencies=None) -> tuple:
    if isinstance(roots, RecursiveFuture):
        return (roots,)
    if dependencies is not None and not hasattr(roots, "__iter__"):
        return (roots,)
    return tuple(roots)


def iter_postorder(nodes, deps_of, *, visiting=None):
    """Yield reachable nodes deterministically in dependency post-order."""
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


def _default_dependencies(node):
    if isinstance(node, RecursiveFuture):
        return node.declared_dependencies
    return ()


def validate(roots, dependencies=None) -> None:
    """Raise CycleError when reachable nodes contain a declared cycle."""
    deps_of = _default_dependencies if dependencies is None else dependencies
    root_nodes = _as_roots(roots, dependencies)
    for _node in iter_postorder(root_nodes, deps_of):
        pass


def _graph_dependencies(node):
    return _default_dependencies(node)


def dependency_graph(roots):
    """Map reachable future steps to their declared future dependencies."""
    root_nodes = _as_roots(roots)
    order = iter_postorder(root_nodes, _graph_dependencies)
    return {node: _graph_dependencies(node) for node in order}


@dataclass(frozen=True)
class FailureOrigin:
    """The failed step and error that caused a dependent's cancellation."""

    step: RecursiveFuture
    error: BaseException


@dataclass(frozen=True)
class Edge:
    """One edge from ``source`` to ``target``; source depends on or returns target."""

    source: RecursiveFuture
    target: RecursiveFuture
    kind: Literal["declared", "returned"]


def _function_name(function) -> str:
    name = getattr(function, "__name__", None)
    if isinstance(name, str) and name:
        return name
    qualname = getattr(function, "__qualname__", None)
    if isinstance(qualname, str) and qualname:
        return qualname
    return type(function).__name__


def _safe_token(value) -> str:
    text = str(value)
    if text and text.isprintable() and not any(ch.isspace() or ch in '#"\\' for ch in text):
        return text
    return json.dumps(text, ensure_ascii=False)


@dataclass(frozen=True)
class GraphShape:
    """A deterministic, read-only snapshot of a graph's declared and returned shape."""

    roots: tuple[RecursiveFuture, ...]
    nodes: tuple[RecursiveFuture, ...]
    edges: tuple[Edge, ...]

    @property
    def dependents(self) -> dict:
        dependents = {}
        for edge in self.edges:
            dependents.setdefault(edge.target, []).append(edge.source)
        return {target: tuple(sources) for target, sources in dependents.items()}

    def to_dict(self) -> dict:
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
        index_of = {id(node): position for position, node in enumerate(self.nodes)}
        root_ids = {id(root) for root in self.roots}
        name_counts = {}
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
            lines.append(f"  {endpoint(edge.target)} -> {endpoint(edge.source)} [{edge.kind}]")
        return "\n".join(lines)

    @staticmethod
    def _successors(node):
        deps = node.declared_dependencies
        returned = node.returned_dependency
        if isinstance(returned, RecursiveFuture):
            return deps + (returned,)
        return deps

    @staticmethod
    def snapshot(roots) -> "GraphShape":
        root_nodes = _as_roots(roots)
        nodes = tuple(iter_postorder(root_nodes, GraphShape._successors))
        edges = []
        for node in nodes:
            for dep in node.declared_dependencies:
                edges.append(Edge(node, dep, "declared"))
            returned = node.returned_dependency
            if isinstance(returned, RecursiveFuture):
                edges.append(Edge(node, returned, "returned"))
        return GraphShape(root_nodes, nodes, tuple(edges))


snapshot = GraphShape.snapshot


class RecursiveGraph:
    """A read-only view of the graph reachable from one or more roots."""

    def __init__(self, roots, *, dependencies=None):
        self._dependencies = dependencies
        self.roots = _as_roots(roots, dependencies)

    def _deps_of(self, node):
        if self._dependencies is not None:
            return self._dependencies(node)
        return _default_dependencies(node)

    def iter_nodes(self):
        yield from iter_postorder(self.roots, self._deps_of)

    def __iter__(self):
        return self.iter_nodes()

    def nodes(self) -> tuple:
        return tuple(self.iter_nodes())

    def dependency_graph(self) -> dict:
        return {node: tuple(self._deps_of(node)) for node in self.iter_nodes()}

    def validate(self) -> "RecursiveGraph":
        for _node in self.iter_nodes():
            pass
        return self

    def shape(self) -> GraphShape:
        return GraphShape.snapshot(self.roots)

    def render(self) -> str:
        return self.shape().render()

    def to_dict(self) -> dict:
        return self.shape().to_dict()

    def failure_origin(self, node):
        return node.failure_origin
