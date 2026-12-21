"""Node parameter specs: the settable surface derived from futures binding."""

from __future__ import annotations

from sequence_extensions.futures import RecursiveFuture

from .config.context import Context
from .config.options import UNSET
from .occurrences import occurrence_of
from .policy import POLICY_KEYS

_SKIP_KINDS = frozenset({"var_positional", "var_keyword"})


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
        records = RecursiveFuture.describe_call(target, *args, **kwargs)
        parent_ids = Params.parent_param_value_ids()
        specs = []
        bound_args = {}
        for item in records:
            if item["kind"] in _SKIP_KINDS:
                continue
            name = item["name"]
            supplied = item["supplied"]
            has_default = item["has_default"]
            default = item["default"]
            annotation = item["type"]
            if supplied:
                value = item["value"]
                bound_args[name] = value
                occurrence = occurrence_of(value)
                if occurrence is not None:
                    spec = ParamSpec(
                        name,
                        annotation,
                        False,
                        None,
                        has_default,
                        value=None,
                        has_value=False,
                        dependency=occurrence,
                        settable=False,
                        read_only=True,
                        reason="supplied by another step",
                    )
                else:
                    propagated = id(value) in parent_ids
                    spec = ParamSpec(
                        name,
                        annotation,
                        not has_default,
                        None if not has_default else default,
                        has_default,
                        value=value,
                        settable=propagated,
                        read_only=not propagated,
                        reason=None if propagated else "the code passes this value explicitly",
                    )
            elif has_default:
                spec = ParamSpec(
                    name,
                    annotation,
                    False,
                    default,
                    True,
                    value=default,
                    settable=True,
                    read_only=False,
                )
            else:
                spec = ParamSpec(
                    name,
                    annotation,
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
            item["name"]
            for item in sorted(
                (record for record in records if record["positional_index"] is not None),
                key=lambda record: record["positional_index"],
            )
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
    def runtime_args_map(node, args, kwargs):
        fn = getattr(node._function, "fn", None)
        if fn is None:
            return {}
        return {
            item["name"]: item["value"]
            for item in RecursiveFuture.describe_call(fn, *args, **kwargs)
            if item["supplied"]
        }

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
