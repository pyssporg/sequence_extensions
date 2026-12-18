"""FlowGraph and FlowNode: the mutable graph value."""

from __future__ import annotations

import inspect

from .config.context import Context
from .config.options import UNSET
from .params import Params


class PlanError(ValueError):
    """A plan entry conflicts with the code-bound graph shape."""


class GraphNodes:
    """Graph-node collection, deduplication, and reference substitution."""

    @staticmethod
    def flatten_nodes(value, out, seen=None, depth=0):
        if depth > 200:
            return
        if isinstance(value, FlowNode):
            if value not in out:
                out.append(value)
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
        if isinstance(value, FlowNode):
            refs = [value]
            if value._has_value:
                return value._value, True, refs
            return None, False, refs
        if isinstance(value, list):
            out = []
            refs = []
            complete = True
            for item in value:
                resolved, ok, sub_refs = GraphNodes.substitute_refs(item)
                refs.extend(sub_refs)
                if not ok:
                    complete = False
                out.append(resolved)
            return out, complete, GraphNodes.unique_node_list(refs)
        if isinstance(value, tuple):
            out = []
            refs = []
            complete = True
            for item in value:
                resolved, ok, sub_refs = GraphNodes.substitute_refs(item)
                refs.extend(sub_refs)
                if not ok:
                    complete = False
                out.append(resolved)
            if hasattr(value, "_fields"):
                rebuilt = type(value)(*out)
            else:
                try:
                    rebuilt = type(value)(out)
                except Exception:
                    rebuilt = tuple(out)
            return rebuilt, complete, GraphNodes.unique_node_list(refs)
        if isinstance(value, dict):
            out = {}
            refs = []
            complete = True
            for key, item in value.items():
                resolved, ok, sub_refs = GraphNodes.substitute_refs(item)
                refs.extend(sub_refs)
                if not ok:
                    complete = False
                out[key] = resolved
            return out, complete, GraphNodes.unique_node_list(refs)
        if isinstance(value, (set, frozenset)):
            out = []
            refs = []
            complete = True
            for item in value:
                resolved, ok, sub_refs = GraphNodes.substitute_refs(item)
                refs.extend(sub_refs)
                if not ok:
                    complete = False
                out.append(resolved)
            try:
                rebuilt = type(value)(out)
            except Exception:
                rebuilt = set(out)
            return rebuilt, complete, GraphNodes.unique_node_list(refs)
        return value, True, []


class FlowNode:
    """One node occurrence in a :class:`FlowGraph`."""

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
        # per-operation execution cache
        self._pass_obj = None
        self._pass_future = None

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
        values, _sources = self.effective_policy()
        return {
            "retries": int(values["retries"]),
            "retry_delay_seconds": float(values["retry_delay_seconds"]),
            "timeout": None if values["timeout"] is None else float(values["timeout"]),
        }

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
        from .config.context import Context

        message = (
            "blocked on an incomplete future inside a node body; return the future "
            "instead (or submit a dependent node)"
        )
        completion = None
        if self._pass_future is not None and self._pass_obj is not None:
            completion_for = getattr(self._pass_obj, "completion_for", None)
            if callable(completion_for):
                completion = completion_for(self)
        if Context.in_node_body():
            if completion is not None and not completion.done():
                raise RuntimeError(message)
            if not self._has_value:
                raise RuntimeError(message)
        if completion is not None:
            from .execution.process import ChildResult

            return ChildResult.unwrap(completion.result())
        if self._has_value:
            return self._value
        if self._pass_future is not None:
            from .execution.process import ChildResult

            return ChildResult.unwrap(self._pass_future.result())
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
        defaults = {"retries": 0, "retry_delay_seconds": 0.0, "timeout": None}
        values = {}
        sources = {}
        for field in ("retries", "retry_delay_seconds", "timeout"):
            if field in self._override_policy:
                values[field] = self._override_policy[field]
                sources[field] = "code"
            elif self._plan_policy is not None:
                values[field] = self._plan_policy.get(field, defaults[field])
                sources[field] = "plan"
            else:
                raw = self._declared_policy.get(field, UNSET)
                if raw is not UNSET:
                    values[field] = raw
                    sources[field] = "node"
                else:
                    values[field] = defaults[field]
                    sources[field] = "builtin"
        return values, sources

    def _spec(self, name):
        for spec in self._specs:
            if spec.name == name:
                return spec
        return None

    def argument_deps(self):
        deps = []
        if self._kind == "gather":
            for dep in self._gather_deps:
                if isinstance(dep, FlowNode) and dep not in deps:
                    deps.append(dep)
            return deps
        for spec in self._specs:
            if spec.dependency is not None and spec.dependency not in deps:
                deps.append(spec.dependency)
        return deps

    def dependency_param_pairs(self):
        pairs = []
        if self._kind == "gather":
            for dep in self._gather_deps:
                if isinstance(dep, FlowNode):
                    pairs.append((dep, None))
            return pairs
        for spec in self._specs:
            if spec.dependency is not None:
                pairs.append((spec.dependency, spec.name))
        return pairs

    def set_value(self, value, *, provisional):
        self._value = value
        self._has_value = True
        self._provisional = bool(provisional)
        self._error = None
        self._needs_rebuild = False

    def clear_value(self):
        self._value = None
        self._has_value = False
        self._provisional = False
        self._error = None
        self._pass_obj = None
        self._pass_future = None

    def build_execution_call(self, resolve_dependency):
        """Build (args, kwargs) using current parameter values and dependencies."""
        args = []
        kwargs = {}
        specs = {spec.name: spec for spec in self._specs}
        if self._kind == "gather":
            args.append(self._gather_template)
            for dep in self._gather_deps:
                args.append(resolve_dependency(dep) if isinstance(dep, FlowNode) else dep)
            return args, kwargs

        for index, raw in enumerate(self._call_args):
            pname = self._layout[index] if index < len(self._layout) else None
            if pname is not None and pname in specs:
                spec = specs[pname]
                if spec.dependency is not None:
                    value = resolve_dependency(spec.dependency)
                elif spec.has_value:
                    value = spec.value
                else:
                    value = raw
                args.append(value)
            else:
                if isinstance(raw, FlowNode):
                    args.append(resolve_dependency(raw))
                else:
                    args.append(raw)
        for key, raw in self._call_kwargs.items():
            spec = specs.get(key)
            if spec is not None:
                if spec.dependency is not None:
                    value = resolve_dependency(spec.dependency)
                elif spec.has_value:
                    value = spec.value
                else:
                    value = raw
                kwargs[key] = value
            else:
                kwargs[key] = resolve_dependency(raw) if isinstance(raw, FlowNode) else raw
        layout_names = {name for name in self._layout if name is not None}
        for spec in self._specs:
            if spec.name in self._call_kwargs:
                continue
            if spec.name in layout_names:
                continue
            if spec.dependency is not None:
                kwargs[spec.name] = resolve_dependency(spec.dependency)
            elif (spec.overridden or spec.plan_bound) and spec.has_value:
                kwargs[spec.name] = spec.value
        return args, kwargs

    def runtime_args_map(self, args, kwargs):
        fn = getattr(self._function, "fn", None)
        if fn is None:
            return {}
        try:
            sig = inspect.signature(fn)
            bound = sig.bind_partial(*args, **kwargs)
        except (TypeError, ValueError):
            return {}
        return dict(bound.arguments)

    def resubmit(self, nf, args, kwargs, *, parent_attempt=None):
        new_specs, layout, _bound = Params.build_param_specs(nf, args, kwargs)
        old_by_name = {spec.name: spec for spec in self._specs}
        merged = []
        for spec in new_specs:
            old = old_by_name.get(spec.name)
            if old is not None:
                if old.overridden:
                    spec.value = old.value
                    spec.base = old.base
                    spec.has_value = old.has_value
                    spec.overridden = True
                elif old.plan_bound:
                    spec.value = old.value
                    spec.base = old.base
                    spec.has_value = old.has_value
                    spec.plan_bound = True
            merged.append(spec)
        self._specs = merged
        self._call_args = tuple(args)
        self._call_kwargs = dict(kwargs)
        self._layout = layout
        self._function = nf
        if parent_attempt is not None:
            self._parent_attempt = parent_attempt

    def apply_plan_entry(self, entry):
        self._auto_resolve = bool(entry["auto_resolve"])
        self._plan_policy = {
            "retries": entry["policy"]["retries"],
            "retry_delay_seconds": entry["policy"]["retry_delay_seconds"],
            "timeout": entry["policy"]["timeout"],
        }
        params = {p["name"]: p for p in entry.get("params", ())}
        if self._kind == "gather":
            return
        for spec in self._specs:
            entry_param = params.get(spec.name)
            if entry_param is None:
                continue
            if spec.dependency is not None:
                continue
            if "value" in entry_param:
                value = entry_param["value"]
                if spec.read_only and spec.has_value and value != spec.value:
                    raise PlanError(
                        f"parameter {spec.name!r} on node {self.name!r} is read-only: "
                        f"{spec.reason or 'bound in code'}"
                    )
                if not spec.read_only:
                    spec.value = value
                    spec.base = value
                    spec.has_value = True
                    spec.plan_bound = True


class FlowGraph:
    """Nodes, edges, policy, auto_resolve, records, and blocked frontier."""

    def __init__(self, root):
        self._root = root
        self.nodes: list[FlowNode] = [root] if root is not None else []
        self._by_identity = {}
        if root is not None:
            self._by_identity[root.identity_key()] = root
        self._plan_entries = {}
        self._plan_applied = set()
        self._records: list[dict] = []

    # ------------------------------------------------------------ #
    # Public members
    # ------------------------------------------------------------ #
    def find(self, name, *, path=None, instance=None):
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
    # Graph construction helpers
    # ------------------------------------------------------------ #
    def set_records(self, records):
        self._records = list(records)

    def apply_plan_if_pending(self, node):
        key = node.identity_key()
        entry = self._plan_entries.get(key)
        if entry is not None and key not in self._plan_applied:
            node.apply_plan_entry(entry)
            self._plan_applied.add(key)

    def add_node(self, node):
        self.nodes.append(node)
        self._by_identity[node.identity_key()] = node
        self.apply_plan_if_pending(node)
        return node

    def next_instance(self, name, path, ctx):
        frame = Context.current_frame()
        if frame is None:
            frame = {}
            ctx.frames.append(frame)
        key = (name, tuple(path))
        count = frame.get(key, 0) + 1
        frame[key] = count
        return count

    def submit_node(self, nf, args, kwargs, ctx):
        parent_path = Context.current_node_path()
        path = parent_path + (nf.name,)
        instance = self.next_instance(nf.name, path, ctx)
        key = (nf.name, path, instance)
        existing = self._by_identity.get(key)
        if existing is not None:
            existing.resubmit(
                nf,
                args,
                kwargs,
                parent_attempt=Context.current_node_attempt(),
            )
            self.apply_plan_if_pending(existing)
            existing.clear_value()
            return existing

        specs, layout, _bound = Params.build_param_specs(nf, args, kwargs)
        node = FlowNode(
            self,
            name=nf.name,
            path=path,
            instance=instance,
            kind="node",
            function=nf,
            specs=specs,
            args=args,
            kwargs=kwargs,
            layout=layout,
            auto_resolve=bool(getattr(nf, "auto_resolve", False)),
            declared_policy=Params._declared_policy(nf),
        )
        node._parent_attempt = Context.current_node_attempt()
        return self.add_node(node)

    def gather_node(self, template, deps, ctx):
        parent_path = Context.current_node_path()
        path = parent_path + ("gather",)
        instance = self.next_instance("gather", path, ctx)
        key = ("gather", path, instance)
        existing = self._by_identity.get(key)
        if existing is not None:
            existing._gather_template = template
            existing._gather_deps = list(deps)
            existing.clear_value()
            return existing
        node = FlowNode(
            self,
            name="gather",
            path=path,
            instance=instance,
            kind="gather",
            function=None,
            specs=[],
            args=(),
            kwargs={},
            layout=(),
            auto_resolve=False,
        )
        node._gather_template = template
        node._gather_deps = list(deps)
        node._parent_attempt = Context.current_node_attempt()
        return self.add_node(node)

    def lookup_target_node(self, target):
        if target is None:
            return self._root
        if isinstance(target, FlowNode):
            if target.graph is not self and target not in self.nodes:
                raise ValueError("target node does not belong to this graph")
            return target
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
