"""FlowGraph and FlowNode: the mutable graph value and occurrence metadata."""

from __future__ import annotations

import concurrent.futures
import functools
import threading

from sequence_extensions.futures import CycleError, RecursiveFuture, RecursiveGraph

from .execution.outcome import ChildResult, ResolvedOutcome
from .node_policy import NodePolicy
from .occurrences import occurrence_of


class GraphNodes:
    """Transient audit projections and deterministic occurrence mapping."""

    @staticmethod
    def outcome(node):
        """Project one occurrence's resolved outcome through public futures state."""
        future = getattr(node, "_future", None)
        return GraphNodes._future_outcome(future, frozenset())

    @staticmethod
    def _future_outcome(future, visiting):
        if future is None or not future.done():
            return None
        marker = id(future)
        if marker in visiting:
            return None
        origin = getattr(future, "failure_origin", None)
        if future.cancelled():
            return ResolvedOutcome("cancelled", None, None, origin)
        try:
            exc = future.exception()
        except BaseException as err:
            exc = err
        if exc is not None:
            return ResolvedOutcome("error", None, exc, origin)
        try:
            raw = future.result()
        except BaseException as err:
            return ResolvedOutcome("error", None, err, origin)
        returned = getattr(future, "returned_dependency", None)
        if returned is not None:
            return GraphNodes._future_outcome(returned, visiting | {marker})
        if isinstance(raw, (RecursiveFuture, concurrent.futures.Future)):
            return GraphNodes._future_outcome(raw, visiting | {marker})
        return ResolvedOutcome("ok", raw, None, None)

    @staticmethod
    def resolved_value(node):
        """Return ``(value, complete)`` for one node from its projected outcome."""
        resolved = GraphNodes.outcome(node)
        if resolved is not None and resolved.status == "ok":
            return ChildResult.unwrap(resolved.value), True
        return None, False

    @staticmethod
    def ordered_occurrences(graph, futures):
        """Map public graph futures to occurrences in deterministic graph order."""
        occurrences = {occurrence_of(future) for future in futures}
        occurrences.discard(None)
        return tuple(node for node in graph.nodes if node in occurrences)

    @staticmethod
    def reachable_occurrences(graph):
        """Project root-reachable futures through the public graph shape."""
        root = graph._root
        if root is None:
            return ()
        if root._future is None:
            return (root,)
        try:
            shape = RecursiveGraph(root._future).shape()
        except CycleError:
            futures = GraphNodes._cycle_safe_reachable_futures(root._future)
        else:
            futures = shape.nodes
        return GraphNodes.ordered_occurrences(graph, futures)

    @staticmethod
    def _cycle_safe_reachable_futures(root):
        """Project a recorded cycle without asking GraphShape to validate it."""
        futures = []
        seen = set()
        stack = [root]
        while stack:
            future = stack.pop()
            marker = id(future)
            if marker in seen:
                continue
            seen.add(marker)
            futures.append(future)
            stack.extend(future.declared_dependencies)
            returned = future.returned_dependency
            if returned is not None:
                stack.append(returned)
        return futures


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
        self._auto_resolve = bool(auto_resolve)
        self._auto_overridden = False
        self._declared_policy = dict(declared_policy or {})
        self._plan_policy = None
        self._override_policy = {}
        self._parent_attempt = None
        self._construct_return_refs = ()
        self._structural_expanded = kind == "gather"
        self._structural_unsupported_return = False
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
        return f"<FlowNode {self._name!r} path={self._path!r} instance={self._instance}>"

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
        if self.graph is None or self._future is None:
            return ()
        futures = [node._future for node in self.graph.nodes if node._future is not None]
        shape = RecursiveGraph(futures).shape()
        sources = shape.dependents.get(self._future, ())
        dependents = set(GraphNodes.ordered_occurrences(self.graph, sources))
        for node in self.graph.nodes:
            if (
                node._future is not None
                and not node._future.done()
                and self in node._construct_return_refs
            ):
                dependents.add(node)
        return tuple(node for node in self.graph.nodes if node in dependents)

    # ------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------ #
    def identity_key(self):
        return (self._name, self._path, self._instance)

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
        self._pruned_overrides = {}
        self._structural_restore = False
        self._structural_document = None
        self._decoded_document = None
        self._structural_dirty = False
        self._plan_parameters = None
        self._original_parameters = None
        self._plan_overrides = {}
        self._plan_synchronized = False
        self._run_lock = threading.Lock()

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
        return any(not GraphNodes.resolved_value(node)[1] for node in self.nodes)

    @property
    def blocked_frontier(self):
        out = []
        for node in self.nodes:
            if GraphNodes.resolved_value(node)[1]:
                continue
            missing = tuple(
                dep for dep in node.argument_deps() if not GraphNodes.resolved_value(dep)[1]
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
        pending = self._pruned_overrides.pop(node.identity_key(), None)
        if pending is not None:
            params, policy, auto_resolve = pending
            for name, value in params.items():
                spec = node._spec(name)
                if spec is not None and not spec.read_only:
                    spec.value = value
                    spec.has_value = True
                    spec.overridden = True
            node._override_policy.update(policy)
            node.auto_resolve = auto_resolve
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
        if rebuild:
            node._construct_return_refs = ()
            node._structural_expanded = False
            self.prune_descendants(node)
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
            return
        self.nodes = kept
        for other in removed:
            params = {
                spec.name: spec.value
                for spec in other._specs
                if spec.dependency is None and spec.overridden and spec.has_value
            }
            if params or other._override_policy:
                self._pruned_overrides[other.identity_key()] = (
                    params,
                    dict(other._override_policy),
                    other.auto_resolve,
                )
            self._by_identity.pop(other.identity_key(), None)
            self._rebuild_nodes.discard(other)
