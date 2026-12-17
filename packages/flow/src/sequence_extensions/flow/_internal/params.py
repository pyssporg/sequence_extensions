"""Node parameter specs: the settable surface and call layout of a FlowNode."""

from __future__ import annotations

import inspect

from .config.context import Context
from .config.options import UNSET, OptionChecks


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
        from .graph import FlowNode

        target = getattr(nf, "fn", nf)
        try:
            sig = inspect.signature(target)
        except (TypeError, ValueError):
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
                if isinstance(value, FlowNode):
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
        return {
            "retries": getattr(nf, "retries", UNSET),
            "retry_delay_seconds": getattr(nf, "retry_delay_seconds", UNSET),
            "timeout": getattr(nf, "timeout", UNSET),
        }
