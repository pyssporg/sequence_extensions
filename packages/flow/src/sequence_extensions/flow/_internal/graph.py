"""FlowGraph and FlowNode: the mutable graph value and occurrence metadata."""

from __future__ import annotations

import concurrent.futures
import functools

from sequence_extensions.futures import RecursiveFuture

from .containers import walk_containers
from .execution.outcome import ChildResult, PartialResult
from .node_policy import NodePolicy
from .occurrences import occurrence_of


class GraphNodes:
    """Graph-node collection, deduplication, and reference substitution."""

    @staticmethod
    def flatten_nodes(value, out, seen=None, depth=0):
        if depth > 200:
            return
        node = occurrence_of(value)
        if node is not None:
            if node not in out:
                out.append(node)
            return
        if isinstance(value, (list, tuple, set, frozenset)):
            if seen is None:
                seen = set()
            marker = id(value)
            if marker in seen:
                return
            seen.add(marker)
            try:
                for item in value:
                    GraphNodes.flatten_nodes(item, out, seen, depth + 1)
            finally:
                seen.discard(marker)
            return
        if isinstance(value, dict):
            if seen is None:
                seen = set()
            marker = id(value)
            if marker in seen:
                return
            seen.add(marker)
            try:
                for item in value.values():
                    GraphNodes.flatten_nodes(item, out, seen, depth + 1)
            finally:
                seen.discard(marker)

    @staticmethod
    def unique_node_list(nodes):
        out = []
        seen = set()
        for node in nodes:
            if id(node) not in seen:
                seen.add(id(node))
                out.append(node)
        return out

    @staticmethod
    def _follow_futures(value, seen=None):
        if seen is None:
            seen = set()
        while True:
            value = ChildResult.unwrap(value)
            while isinstance(value, PartialResult):
                value = ChildResult.unwrap(value.value)
            if not isinstance(value, (RecursiveFuture, concurrent.futures.Future)):
                return value, True
            marker = id(value)
            if marker in seen or not value.done() or value.cancelled():
                return None, False
            seen.add(marker)
            try:
                value = value.result()
            except BaseException:
                return None, False

    @staticmethod
    def resolved_value(node, visiting=None, cache=None):
        """Return ``(value, complete)`` for one node from its future raw outcome."""
        if cache is None:
            cache = {}
        if node in cache:
            return cache[node]
        if visiting is None:
            visiting = set()
        if node in visiting:
            return (None, False)
        future = getattr(node, "_future", None)
        if future is None or not future.done():
            result = (None, False)
            cache[node] = result
            return result
        visiting.add(node)
        try:
            try:
                raw = future.result()
            except BaseException:
                result = (None, False)
            else:
                raw, followed = GraphNodes._follow_futures(raw)
                if not followed:
                    result = (None, False)
                else:
                    resolved, complete, _refs = GraphNodes.substitute_refs(
                        raw, lambda ref: GraphNodes.resolved_value(ref, visiting, cache)
                    )
                    result = (resolved, complete)
        finally:
            visiting.discard(node)
        cache[node] = result
        return result

    @staticmethod
    def substitute_refs(value, resolver):
        refs = []
        complete = True

        def leaf(item):
            nonlocal complete
            node = occurrence_of(item)
            if node is not None:
                refs.append(node)
                resolved, done = resolver(node)
                if done:
                    return resolved
                complete = False
                return None
            resolved, done = GraphNodes._follow_futures(item)
            if not done:
                complete = False
                return None
            return resolved

        resolved = walk_containers(
            value,
            leaf=leaf,
            is_leaf=lambda item: occurrence_of(item) is not None,
            mapping_types=(dict,),
            set_fallback=True,
        )
        return resolved, complete, GraphNodes.unique_node_list(refs)


class FlowNode:
    """Metadata record for one node occurrence in a :class:`FlowGraph`."""

    is_flow_node = True

    def __init__(
        self,
        graph,
        *,
        name,
        path,
        instance,
        kind="node",
        function=None,
        specs=(),
        args=(),
        kwargs=None,
        layout=(),
        auto_resolve=False,
        declared_policy=None,
    ):
        self.graph = graph
        self._name = name
        self._path = tuple(path)
        self._instance = int(instance)
        self._kind = kind
        self._function = function
        self._specs = list(specs)
        self._call_args = tuple(args)
        self._call_kwargs = dict(kwargs or {})
        self._layout = list(layout)
        self._auto_resolve = bool(auto_resolve)
        self._declared_policy = dict(declared_policy or {})
        self._plan_policy = None
        self._override_policy = {}
        self._parent_attempt = None
        self._return_refs = []
        self._runtime_param_values = {}
        self._gather_template = None
        self._gather_deps = []
        self._future = None
        self._future_process = False
        self._process_body = None
        self._synced_arguments = None
        self._active_pass = None
        if function is not None:
            from .execution.node_future import NodeFuture

            self._configure_initial_future(process=NodeFuture.creation_process(self))

    def __repr__(self):
        return (
            f"<FlowNode {self._name!r} path={self._path!r} "
            f"instance={self._instance}>"
        )

    # ------------------------------------------------------------ #
    # Public members
    # ------------------------------------------------------------ #
    @property
    def name(self):
        return self._name

    @property
    def path(self):
        return self._path

    @property
    def instance(self):
        return self._instance

    @property
    def params(self):
        out = {}
        for spec in self._specs:
            if spec.dependency is not None:
                continue
            out[spec.name] = spec.value if spec.has_value else None
        return out

    @property
    def policy(self):
        return NodePolicy.public_values(self)

    @property
    def auto_resolve(self):
        return self._auto_resolve

    @auto_resolve.setter
    def auto_resolve(self, value):
        if not isinstance(value, bool):
            raise ValueError("auto_resolve must be true or false")
        self._auto_resolve = value

    def __iter__(self):
        raise RuntimeError("a flow node is not iterable; pass it as an argument or use gather(...)")

    @property
    def dependents(self):
        if self.graph is None:
            return ()
        found = []
        for node in self.graph.nodes:
            if node is self:
                continue
            if any(dep is self for dep in node.argument_deps()) or any(
                ref is self for ref in node._return_refs
            ):
                found.append(node)
        return tuple(found)

    # ------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------ #
    def identity_key(self):
        return (self._name, self._path, self._instance)

    def effective_policy(self):
        return NodePolicy.effective(self)

    def _configure_initial_future(self, *, process=False):
        from .execution.node_future import NodeFuture

        return NodeFuture.build(self, process=process)

    def _future_body_function(self):
        @functools.wraps(self._function.fn)
        def run_body(*args, **kwargs):
            pass_ = self._active_pass
            if pass_ is None:
                raise RuntimeError(f"node {self.name!r} has no active execution pass")
            return pass_.run_node_body(self, args, kwargs)

        return run_body

    def _record_future_attempt(self, attempt, status, error, duration):
        pass_ = self._active_pass
        if pass_ is None:
            return
        pass_.on_future_attempt(self, attempt, status, error, duration)

    def _record_future_resolved(self, _step, status, value, error, origin):
        pass_ = self._active_pass
        if pass_ is None:
            return
        pass_.on_future_resolved(self, status, value, error, origin)

    def _spec(self, name):
        for spec in self._specs:
            if spec.name == name:
                return spec
        return None

    def argument_deps(self):
        deps = []
        if self._kind == "gather":
            for dep in self._gather_deps:
                node = occurrence_of(dep)
                if node is not None and node not in deps:
                    deps.append(node)
            return deps
        for spec in self._specs:
            if spec.dependency is not None:
                node = occurrence_of(spec.dependency)
                if node is not None and node not in deps:
                    deps.append(node)
        return deps

    def dependency_param_pairs(self):
        pairs = []
        if self._kind == "gather":
            for dep in self._gather_deps:
                node = occurrence_of(dep)
                if node is not None:
                    pairs.append((node, None))
            return pairs
        for spec in self._specs:
            if spec.dependency is not None:
                node = occurrence_of(spec.dependency)
                if node is not None:
                    pairs.append((node, spec.name))
        return pairs

class FlowGraph:
    """Nodes, edges, auto_resolve, records, and blocked frontier."""

    def __init__(self, root):
        self._root = root
        self.nodes: list[FlowNode] = [root] if root is not None else []
        self._by_identity = {}
        if root is not None:
            self._by_identity[root.identity_key()] = root
        self._records: list[dict] = []
        self._rebuild_nodes: set[FlowNode] = set()

    # ------------------------------------------------------------ #
    # Public members
    # ------------------------------------------------------------ #
    def find(self, name, *, path=None, instance=None):
        if not isinstance(name, str):
            node = occurrence_of(name)
            if node is not None:
                if node.graph is not self and node not in self.nodes:
                    raise ValueError("target node does not belong to this graph")
                if path is not None and tuple(path) != tuple(node.path):
                    raise ValueError(f"unknown node {name!r}")
                if instance is not None and node.instance != instance:
                    raise ValueError(f"unknown node {name!r}")
                return node
            raise TypeError(f"find() expects a node name or handle, got {name!r}")
        matches = []
        for node in self.nodes:
            if node.name != name:
                continue
            if path is not None and tuple(path) != tuple(node.path):
                continue
            if instance is not None and node.instance != instance:
                continue
            matches.append(node)
        if not matches:
            raise ValueError(f"unknown node {name!r}")
        if len(matches) > 1:
            raise ValueError(
                f"node {name!r} is ambiguous; specify path or instance ({len(matches)} occurrences)"
            )
        return matches[0]

    @property
    def records(self):
        return list(self._records)

    @property
    def has_unresolved_nodes(self):
        cache = {}
        return any(
            not GraphNodes.resolved_value(node, cache=cache)[1] for node in self.nodes
        )

    @property
    def blocked_frontier(self):
        cache = {}
        out = []
        for node in self.nodes:
            if GraphNodes.resolved_value(node, cache=cache)[1]:
                continue
            missing = tuple(
                dep
                for dep in node.argument_deps()
                if not GraphNodes.resolved_value(dep, cache=cache)[1]
            )
            if missing:
                out.append((node, missing))
        return out

    # ------------------------------------------------------------ #
    # Graph storage helpers
    # ------------------------------------------------------------ #
    def set_records(self, records):
        self._records = list(records)

    def add_node(self, node):
        self.nodes.append(node)
        self._by_identity[node.identity_key()] = node
        return node

    def node_by_identity(self, key):
        return self._by_identity.get(key)

    def lookup_target_node(self, target):
        if target is None:
            return self._root
        node = occurrence_of(target)
        if node is not None:
            if node.graph is not self and node not in self.nodes:
                raise ValueError("target node does not belong to this graph")
            return node
        if getattr(target, "is_node_function", False):
            matches = [node for node in self.nodes if node._function is target]
            if not matches:
                matches = [node for node in self.nodes if node.name == target.name]
            if len(matches) != 1:
                raise ValueError(
                    f"node {target.name!r} is ambiguous; use graph.find(...) to select one"
                )
            return matches[0]
        if isinstance(target, str):
            raise ValueError(
                "a bare name is not a target; use graph.find(name, ...) to select a node"
            )
        raise TypeError(f"unsupported node target {target!r}")

    def needs_rebuild(self, node):
        return node in self._rebuild_nodes

    def clear_rebuild(self, node):
        self._rebuild_nodes.discard(node)

    def invalidate(self, node, *, rebuild):
        node._return_refs = []
        if rebuild:
            self._rebuild_nodes.add(node)

    def prune_descendants(self, node):
        prefix = node._path
        removed = []
        kept = []
        for other in self.nodes:
            if (
                other is not node
                and len(other._path) > len(prefix)
                and other._path[: len(prefix)] == prefix
            ):
                removed.append(other)
            else:
                kept.append(other)
        if not removed:
            node._return_refs = []
            return
        removed_set = set(removed)
        self.nodes = kept
        for other in removed:
            self._by_identity.pop(other.identity_key(), None)
            self._rebuild_nodes.discard(other)
        for other in kept:
            other._return_refs = [ref for ref in other._return_refs if ref not in removed_set]
        node._return_refs = []
