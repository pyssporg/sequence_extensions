"""The read-only graph surface: traversal, shape, validation, failure origin."""

import json
from dataclasses import dataclass
from typing import Literal

from ._internal.core import FailureOrigin, function_name
from ._internal.errors import CycleError
from .recursive_future import RecursiveFuture

# Preserve the public module path of the shared internal type.
FailureOrigin.__module__ = __name__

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
    if isinstance(roots, (str, bytes)) or not hasattr(roots, "__iter__"):
        return (roots,)
    return tuple(roots)


def iter_postorder(nodes, deps_of, *, visiting=None):
    """Yield reachable nodes deterministically in dependency post-order."""
    if visiting is None:
        visiting = set()
    seen = set()

    for node in nodes:
        nid = id(node)
        if nid in visiting:
            raise CycleError("dependency cycle detected")
        if nid in seen:
            continue
        visiting.add(nid)
        seen.add(nid)
        stack = [[node, None]]
        try:
            stack[-1][1] = iter(deps_of(node))
            while stack:
                frame = stack[-1]
                current = frame[0]
                try:
                    dep = next(frame[1])
                except StopIteration:
                    stack.pop()
                    try:
                        yield current
                    finally:
                        visiting.discard(id(current))
                    continue
                dep_id = id(dep)
                if dep_id in visiting:
                    raise CycleError("dependency cycle detected")
                if dep_id in seen:
                    continue
                visiting.add(dep_id)
                seen.add(dep_id)
                stack.append([dep, None])
                stack[-1][1] = iter(deps_of(dep))
        finally:
            for active, _deps in stack:
                visiting.discard(id(active))


def _default_dependencies(node):
    if isinstance(node, RecursiveFuture):
        return node.declared_dependencies
    deps = getattr(node, "declared_dependencies", ())
    return () if deps is None else tuple(deps)


def validate(roots, dependencies=None) -> None:
    """Raise CycleError when reachable nodes contain a declared cycle."""
    deps_of = _default_dependencies if dependencies is None else dependencies
    root_nodes = _as_roots(roots, dependencies)
    for _node in iter_postorder(root_nodes, deps_of):
        pass


def dependency_graph(roots):
    """Map reachable future steps to their declared future dependencies."""
    root_nodes = _as_roots(roots)
    order = iter_postorder(root_nodes, _default_dependencies)
    return {node: _default_dependencies(node) for node in order}


@dataclass(frozen=True)
class Edge:
    """One edge from ``source`` to ``target``; source depends on or returns target."""

    source: RecursiveFuture
    target: RecursiveFuture
    kind: Literal["declared", "returned"]


def _safe_token(value) -> str:
    text = str(value)
    if text and text.isprintable() and not any(ch.isspace() or ch in '#"\\' for ch in text):
        return text
    return json.dumps(text, ensure_ascii=False)


def _node_name(node):
    name = getattr(node, "name", None)
    return node if name is None else name


def _node_function_name(node) -> str:
    function = getattr(node, "function", None)
    if function is None:
        return type(node).__name__
    return function_name(function)


def _returned_dependency(node):
    return getattr(node, "returned_dependency", None)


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
                    "name": str(_node_name(node)),
                    "function": _node_function_name(node),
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
            name = str(_node_name(node))
            name_counts[name] = name_counts.get(name, 0) + 1

        def endpoint(node) -> str:
            name = str(_node_name(node))
            token = _safe_token(name)
            if name_counts[name] > 1:
                return f"{token}#{index_of[id(node)]}"
            return token

        lines = ["nodes:"]
        if not self.nodes:
            lines.append("  (none)")
        for position, node in enumerate(self.nodes):
            name_token = _safe_token(_node_name(node))
            function_token = _safe_token(_node_function_name(node))
            marker = " [root]" if id(node) in root_ids else ""
            lines.append(f"  [{position}] {name_token} ({function_token}){marker}")
        lines.append("edges:")
        if not self.edges:
            lines.append("  (none)")
        for edge in self.edges:
            lines.append(f"  {endpoint(edge.target)} -> {endpoint(edge.source)} [{edge.kind}]")
        return "\n".join(lines)

    @staticmethod
    def _successors(node, deps_of=None):
        if deps_of is None:
            deps_of = _default_dependencies
        deps = tuple(deps_of(node) or ())
        returned = _returned_dependency(node)
        if returned is not None:
            return deps + (returned,)
        return deps

    @staticmethod
    def snapshot(roots, dependencies=None) -> "GraphShape":
        deps_of = _default_dependencies if dependencies is None else dependencies
        declared = {}

        def cached_deps(node):
            key = id(node)
            if key not in declared:
                declared[key] = tuple(deps_of(node) or ())
            return declared[key]

        root_nodes = _as_roots(roots, dependencies)
        nodes = tuple(
            iter_postorder(
                root_nodes,
                lambda node: GraphShape._successors(node, cached_deps),
            )
        )
        edges = []
        for node in nodes:
            for dep in cached_deps(node):
                edges.append(Edge(node, dep, "declared"))
            returned = _returned_dependency(node)
            if returned is not None:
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
        return GraphShape.snapshot(self.roots, dependencies=self._dependencies)

    def render(self) -> str:
        return self.shape().render()

    def to_dict(self) -> dict:
        return self.shape().to_dict()

    def failure_origin(self, node):
        return node.failure_origin
