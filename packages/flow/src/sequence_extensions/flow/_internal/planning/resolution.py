"""Plan, parameter, and policy driven graph operations outside the graph model."""

from __future__ import annotations

import weakref

from ..config.context import Context
from ..config.options import UNSET, OptionChecks
from ..graph import FlowNode
from ..occurrences import occurrence_of
from ..params import Params
from ..policy import POLICY_KEYS


class PlanError(ValueError):
    """A plan entry conflicts with the code-bound graph shape."""


class _PlanOverlay:
    __slots__ = ("entries", "applied")

    def __init__(self):
        self.entries = {}
        self.applied = set()


_PLAN_OVERLAYS: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


class NodeResolver:
    """Build, resubmit, override, and plan-resolve nodes against a graph."""

    @staticmethod
    def _overlay(graph):
        overlay = _PLAN_OVERLAYS.get(graph)
        if overlay is None:
            overlay = _PlanOverlay()
            _PLAN_OVERLAYS[graph] = overlay
        return overlay

    @staticmethod
    def register_plan_entries(graph, entries):
        overlay = _PlanOverlay()
        _PLAN_OVERLAYS[graph] = overlay
        for entry in entries:
            key = (entry["name"], tuple(entry["path"]), entry["instance"])
            overlay.entries[key] = entry

    @staticmethod
    def apply_plan_if_pending(graph, node):
        overlay = _PLAN_OVERLAYS.get(graph)
        if overlay is None:
            return
        key = node.identity_key()
        entry = overlay.entries.get(key)
        if entry is not None and key not in overlay.applied:
            NodeResolver.apply_plan_entry(node, entry)
            overlay.applied.add(key)
            from ..execution.node_future import NodeFuture

            NodeFuture.sync(node, Context.current_context())

    @staticmethod
    def unconsumed_override_error(graph):
        overlay = _PLAN_OVERLAYS.get(graph)
        if overlay is None:
            return None
        missing = [key for key in overlay.entries if key not in overlay.applied]
        if not missing:
            return None
        identities = ", ".join(
            f"{name!r} path={path!r} instance={instance}" for name, path, instance in missing
        )
        return PlanError(f"unconsumed override(s) on Execute: {identities}")

    @staticmethod
    def apply_plan_entry(node, entry):
        if "auto_resolve" in entry:
            node._auto_resolve = bool(entry["auto_resolve"])
            node._auto_overridden = True
        node._plan_policy = dict(entry.get("policy", {}))
        if node._kind == "gather":
            return
        for param in entry.get("params", ()):
            if "value" not in param:
                continue
            spec = node._spec(param["name"])
            identity = f"{node.name!r} path={node.path!r} instance={node.instance}"
            if spec is None:
                raise PlanError(f"unknown parameter {param['name']!r} on {identity}")
            if spec.dependency is not None or spec.read_only:
                raise PlanError(
                    f"parameter {spec.name!r} on {identity} is read-only: "
                    f"{spec.reason or 'bound in code'}"
                )
            spec.value = param["value"]
            spec.has_value = True
            spec.overridden = True

    @staticmethod
    def next_instance(name, path, ctx):
        frame = Context.current_frame()
        if frame is None:
            frame = {}
            ctx.frames.append(frame)
        key = (name, tuple(path))
        count = frame.get(key, 0) + 1
        frame[key] = count
        return count

    @staticmethod
    def build_root_node(nf, args, kwargs):
        root = FlowNode(
            None,
            name=nf.name,
            path=(nf.name,),
            instance=1,
            kind="node",
            function=nf,
            specs=Params.build_root_specs(nf, args, kwargs),
            args=args,
            kwargs=kwargs,
            auto_resolve=bool(getattr(nf, "auto_resolve", False)),
            declared_policy=Params._declared_policy(nf),
        )
        root._parent_attempt = None
        return root

    @staticmethod
    def submit_node(graph, nf, args, kwargs, ctx):
        parent_path = Context.current_node_path()
        path = parent_path + (nf.name,)
        instance = NodeResolver.next_instance(nf.name, path, ctx)
        key = (nf.name, path, instance)
        existing = graph.node_by_identity(key)
        if existing is not None:
            # Re-expanding an existing graph reuses the occurrence at the same
            # identity so overrides and the owned future survive; a new call in
            # a new frame still allocates the next instance and is fresh.
            Params.resubmit(
                existing,
                nf,
                args,
                kwargs,
                parent_attempt=Context.current_node_attempt(),
            )
            NodeResolver.apply_plan_if_pending(graph, existing)
            from ..execution.node_future import NodeFuture

            existing._active_pass = getattr(ctx, "pass_obj", None)
            NodeFuture.sync(existing, ctx)
            return existing

        node = FlowNode(
            graph,
            name=nf.name,
            path=path,
            instance=instance,
            kind="node",
            function=nf,
            specs=Params.build_param_specs(nf, args, kwargs),
            args=args,
            kwargs=kwargs,
            auto_resolve=bool(getattr(nf, "auto_resolve", False)),
            declared_policy=Params._declared_policy(nf),
        )
        node._parent_attempt = Context.current_node_attempt()
        node._active_pass = getattr(ctx, "pass_obj", None)
        graph.add_node(node)
        NodeResolver.apply_plan_if_pending(graph, node)
        from ..execution.node_future import NodeFuture

        NodeFuture.sync(node, ctx)
        return node

    @staticmethod
    def gather_node(graph, template, deps, ctx):
        parent_path = Context.current_node_path()
        path = parent_path + ("gather",)
        instance = NodeResolver.next_instance("gather", path, ctx)
        key = ("gather", path, instance)
        existing = graph.node_by_identity(key)
        normalized = []
        for dep in deps:
            node = occurrence_of(dep)
            normalized.append(node if node is not None else dep)
        if existing is not None:
            existing._gather_template = template
            existing._gather_deps = list(normalized)
            from ..execution.node_future import NodeFuture

            existing._active_pass = getattr(ctx, "pass_obj", None)
            NodeFuture.sync(existing, ctx, force=True)
            return existing
        node = FlowNode(
            graph,
            name="gather",
            path=path,
            instance=instance,
            kind="gather",
            function=None,
            specs=[],
            args=(),
            kwargs={},
            auto_resolve=False,
        )
        node._gather_template = template
        node._gather_deps = list(normalized)
        node._parent_attempt = Context.current_node_attempt()
        node._active_pass = getattr(ctx, "pass_obj", None)
        graph.add_node(node)
        node._configure_initial_future(process=False)
        NodeResolver.apply_plan_if_pending(graph, node)
        from ..execution.node_future import NodeFuture

        NodeFuture.sync(node, ctx)
        return node

    @staticmethod
    def validate_policy_mapping(policy):
        if not isinstance(policy, dict):
            raise ValueError(f"policy must be a dict, got {policy!r}")
        unknown = set(policy) - set(POLICY_KEYS)
        if unknown:
            raise ValueError(f"unknown policy key(s) {sorted(unknown)}")
        OptionChecks.validate_node_policy(
            **{field: policy.get(field, UNSET) for field in POLICY_KEYS}
        )
        return dict(policy)

    @staticmethod
    def override(graph, target, *, params=None, policy=None, auto_resolve=None):
        if params is not None:
            if not isinstance(params, dict):
                raise ValueError(f"params must be a dict, got {params!r}")
            for name, _value in params.items():
                spec = target._spec(name)
                if spec is None:
                    raise ValueError(f"unknown parameter {name!r} on node {target.name!r}")
                if spec.read_only:
                    raise ValueError(
                        f"parameter {name!r} on node {target.name!r} is read-only: "
                        f"{spec.reason or 'bound in code'}"
                    )
                if not spec.settable:
                    raise ValueError(f"parameter {name!r} on node {target.name!r} is not settable")
        policy_override = None
        if policy is not None:
            if not isinstance(policy, dict):
                raise ValueError(f"policy must be a dict, got {policy!r}")
            policy_override = NodeResolver.validate_policy_mapping(policy)
        if auto_resolve is not None and not isinstance(auto_resolve, bool):
            raise ValueError("auto_resolve must be true or false")
        if params:
            for name, value in params.items():
                spec = target._spec(name)
                spec.value = value
                spec.has_value = True
                spec.overridden = True
        if policy_override:
            target._override_policy.update(policy_override)
        if auto_resolve is not None:
            target.auto_resolve = auto_resolve
            target._auto_overridden = True
        if params or policy_override:
            graph.invalidate(target, rebuild=True)
            from ..execution.node_future import NodeFuture

            NodeFuture.sync(target, Context.current_context(), force=True)
        return target

    @staticmethod
    def reset_overrides(graph, target):
        for spec in target._specs:
            if spec.dependency is None:
                spec.value = spec.base
                spec.has_value = spec.base is not None or spec.has_default or not spec.required
                spec.overridden = False
        target._override_policy.clear()
        graph.invalidate(target, rebuild=True)
        from ..execution.node_future import NodeFuture

        NodeFuture.sync(target, Context.current_context(), force=True)
        return target
