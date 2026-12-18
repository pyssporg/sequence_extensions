"""Node parameter specs: the settable surface and call layout of a FlowNode."""

from __future__ import annotations

import inspect

from .config.context import Context
from .config.options import UNSET, OptionChecks
from .policy import POLICY_KEYS


class ParamSpec:
    __slots__ = (
        "name",
        "type",
        "required",
        "default",
        "has_default",
        "value",
        "base",
        "has_value",
        "dependency",
        "settable",
        "read_only",
        "reason",
        "overridden",
        "plan_bound",
    )

    def __init__(
        self,
        name,
        type_name,
        required,
        default,
        has_default,
        *,
        value=None,
        has_value=True,
        dependency=None,
        settable=True,
        read_only=False,
        reason=None,
    ):
        self.name = name
        self.type = type_name
        self.required = required
        self.default = default
        self.has_default = has_default
        self.value = value
        self.base = value
        self.has_value = has_value
        self.dependency = dependency
        self.settable = settable
        self.read_only = read_only
        self.reason = reason
        self.overridden = False
        self.plan_bound = False


class Params:
    """Parameter-spec construction and declared-policy extraction."""

    @staticmethod
    def parent_param_value_ids():
        node = Context.current_node()
        if node is None:
            return set()
        return {id(value) for value in getattr(node, "_runtime_param_values", {}).values()}

    @staticmethod
    def build_param_specs(nf, args, kwargs):
        target = getattr(nf, "fn", nf)
        sig = OptionChecks.try_signature(target)
        if sig is None:
            return [], [], {}
        infos = OptionChecks.signature_parameters(sig)
        try:
            bound = sig.bind_partial(*args, **kwargs)
        except TypeError:
            bound = None
        bound_args = dict(bound.arguments) if bound is not None else {}
        parent_ids = Params.parent_param_value_ids()
        specs = []
        for name, p, ann in infos:
            supplied = name in bound_args
            has_default = p.default is not inspect.Parameter.empty
            if supplied:
                value = bound_args[name]
                if getattr(value, "is_flow_node", False):
                    spec = ParamSpec(
                        name,
                        ann,
                        False,
                        None,
                        has_default,
                        value=None,
                        has_value=False,
                        dependency=value,
                        settable=False,
                        read_only=True,
                        reason="supplied by another step",
                    )
                else:
                    propagated = id(value) in parent_ids
                    spec = ParamSpec(
                        name,
                        ann,
                        not has_default,
                        None if not has_default else p.default,
                        has_default,
                        value=value,
                        settable=propagated,
                        read_only=not propagated,
                        reason=None if propagated else "the code passes this value explicitly",
                    )
            elif has_default:
                spec = ParamSpec(
                    name,
                    ann,
                    False,
                    p.default,
                    True,
                    value=p.default,
                    settable=True,
                    read_only=False,
                )
            else:
                spec = ParamSpec(
                    name,
                    ann,
                    True,
                    None,
                    False,
                    value=None,
                    has_value=False,
                    settable=True,
                    read_only=False,
                )
            specs.append(spec)
        positional_names = [
            name
            for name, p in sig.parameters.items()
            if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
        ]
        layout = [
            positional_names[i] if i < len(positional_names) else None
            for i in range(len(args))
        ]
        return specs, layout, bound_args

    @staticmethod
    def build_root_specs(nf, args, kwargs):
        specs, layout, bound_args = Params.build_param_specs(nf, args, kwargs)
        for spec in specs:
            if spec.dependency is None:
                spec.settable = True
                spec.read_only = False
                spec.reason = None
        return specs, layout, bound_args

    @staticmethod
    def _declared_policy(nf):
        return {field: getattr(nf, field, UNSET) for field in POLICY_KEYS}

    @staticmethod
    def build_execution_call(node, resolve_dependency):
        """Build (args, kwargs) using current parameter values and dependencies."""
        args = []
        kwargs = {}
        specs = {spec.name: spec for spec in node._specs}
        if node._kind == "gather":
            args.append(node._gather_template)
            for dep in node._gather_deps:
                args.append(
                    resolve_dependency(dep) if getattr(dep, "is_flow_node", False) else dep
                )
            return args, kwargs

        for index, raw in enumerate(node._call_args):
            pname = node._layout[index] if index < len(node._layout) else None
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
                if getattr(raw, "is_flow_node", False):
                    args.append(resolve_dependency(raw))
                else:
                    args.append(raw)
        for key, raw in node._call_kwargs.items():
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
                kwargs[key] = (
                    resolve_dependency(raw) if getattr(raw, "is_flow_node", False) else raw
                )
        layout_names = {name for name in node._layout if name is not None}
        for spec in node._specs:
            if spec.name in node._call_kwargs:
                continue
            if spec.name in layout_names:
                continue
            if spec.dependency is not None:
                kwargs[spec.name] = resolve_dependency(spec.dependency)
            elif (spec.overridden or spec.plan_bound) and spec.has_value:
                kwargs[spec.name] = spec.value
        return args, kwargs

    @staticmethod
    def runtime_args_map(node, args, kwargs):
        fn = getattr(node._function, "fn", None)
        if fn is None:
            return {}
        sig = OptionChecks.try_signature(fn)
        if sig is None:
            return {}
        try:
            bound = sig.bind_partial(*args, **kwargs)
        except (TypeError, ValueError):
            return {}
        return dict(bound.arguments)

    @staticmethod
    def resubmit(node, nf, args, kwargs, *, parent_attempt=None):
        new_specs, layout, _bound = Params.build_param_specs(nf, args, kwargs)
        old_by_name = {spec.name: spec for spec in node._specs}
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
        node._specs = merged
        node._call_args = tuple(args)
        node._call_kwargs = dict(kwargs)
        node._layout = layout
        node._function = nf
        if parent_attempt is not None:
            node._parent_attempt = parent_attempt
