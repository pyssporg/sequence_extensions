"""FlowGraph and FlowNode: the mutable graph value and occurrence metadata."""

from __future__ import annotations

import functools

from .config.context import Context
from .containers import walk_containers
from .execution.outcome import ChildResult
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
    def substitute_refs(value):
        refs = []
        complete = True

        def leaf(item):
            nonlocal complete
            node = occurrence_of(item)
            if node is not None:
                refs.append(node)
                if node._has_value:
                    return node._value
                complete = False
                return None
            return item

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
        self._value = None
        self._has_value = False
        self._provisional = False
        self._error = None
        self._needs_rebuild = False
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
        self._eager_children = []
        self._pending_result = None
        self._pending_result_set = False
        if function is not None:
            from .execution.node_future import NodeFuture

            self._configure_initial_future(process=NodeFuture.creation_process(self))

    def __repr__(self):
        return (
            f"<FlowNode {self._name!r} path={self._path!r} "
            f"instance={self._instance} valued={self._has_value}>"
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

    @property
    def value(self):
        return self._value if self._has_value else None

    @property
    def provisional(self):
        return self._provisional

    def result(self):
        message = (
            "blocked on an incomplete future inside a node body; return the future "
            "instead (or submit a dependent node)"
        )
        ctx = Context.current_context()
        pass_ = ctx.pass_obj if ctx is not None else None
        future = None
        completion = None
        if pass_ is not None:
            future = pass_.future_for(self)
            completion_for = getattr(pass_, "completion_for", None)
            if callable(completion_for):
                completion = completion_for(self)
        if Context.in_node_body():
            if completion is not None and not completion.done():
                raise RuntimeError(message)
            if not self._has_value:
                raise RuntimeError(message)
        if completion is not None:
            return ChildResult.unwrap(completion.result())
        if self._has_value:
            return self._value
        if future is not None:
            return ChildResult.unwrap(future.result())
        if self._error is not None:
            raise self._error
        raise RuntimeError(f"node {self.name!r} has no value yet; resolve or run the graph first")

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

    def set_value(self, value, *, provisional):
        self._value = value
        self._has_value = True
        self._provisional = bool(provisional)
        self._error = None
        self._needs_rebuild = False
        self._pending_result = None
        self._pending_result_set = False

    def clear_value(self):
        self._value = None
        self._has_value = False
        self._provisional = False
        self._error = None
        self._pending_result = None
        self._pending_result_set = False


class FlowGraph:
    """Nodes, edges, auto_resolve, records, and blocked frontier."""

    def __init__(self, root):
        self._root = root
        self.nodes: list[FlowNode] = [root] if root is not None else []
        self._by_identity = {}
        if root is not None:
            self._by_identity[root.identity_key()] = root
        self._records: list[dict] = []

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
        return any(not node._has_value for node in self.nodes)

    @property
    def blocked_frontier(self):
        out = []
        for node in self.nodes:
            if node._has_value:
                continue
            missing = tuple(dep for dep in node.argument_deps() if not dep._has_value)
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

    def reverse_dependents(self):
        reverse = {node: [] for node in self.nodes}
        for node in self.nodes:
            for dep in node.argument_deps():
                if dep in reverse and node not in reverse[dep]:
                    reverse[dep].append(node)
            for ref in node._return_refs:
                if ref in reverse and node not in reverse[ref]:
                    reverse[ref].append(node)
        return reverse

    def invalidate(self, node, *, rebuild):
        reverse = self.reverse_dependents()
        node.clear_value()
        node._needs_rebuild = bool(rebuild)
        node._return_refs = []
        stack = [node]
        seen = {node}
        while stack:
            current = stack.pop()
            for dependent in reverse.get(current, ()):
                if dependent in seen:
                    continue
                seen.add(dependent)
                dependent.clear_value()
                stack.append(dependent)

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
        for other in kept:
            other._return_refs = [ref for ref in other._return_refs if ref not in removed_set]
        node._return_refs = []
