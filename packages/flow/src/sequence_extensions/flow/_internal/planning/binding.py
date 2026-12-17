"""Plan input binding and strict plan-to-flow validation."""

from __future__ import annotations

import inspect

from ..config.options import OptionChecks


class PlanBinding:
    """Bind root inputs to a plan and validate plan entries against the flow."""

    @staticmethod
    def signature_param_specs(nf):
        try:
            sig = inspect.signature(nf.fn)
        except (TypeError, ValueError):
            return []
        return OptionChecks.signature_parameters(sig)

    @staticmethod
    def has_var_keyword(fn):
        try:
            sig = inspect.signature(fn)
        except (TypeError, ValueError):
            return False
        return any(p.kind is p.VAR_KEYWORD for p in sig.parameters.values())

    @staticmethod
    def root_inputs_from_plan(node, decoded):
        fn = node.fn
        try:
            sig = inspect.signature(fn)
        except (TypeError, ValueError):
            sig = None
        values = {}
        required_missing = []
        for entry in decoded["parameters"]:
            name = entry["name"]
            if "value" in entry:
                values[name] = entry["value"]
            elif entry.get("required"):
                required_missing.append(name)
            elif "default" in entry:
                values[name] = entry["default"]
        if required_missing:
            raise ValueError(f"missing required root parameter(s): {', '.join(required_missing)}")
        if sig is not None:
            sig_names = set(sig.parameters)
            unknown = set(values) - sig_names
            if unknown and not any(p.kind is p.VAR_KEYWORD for p in sig.parameters.values()):
                raise ValueError(f"unknown root input(s) {sorted(unknown)} in plan")
        args, kwargs = PlanBinding.bind_inputs(fn, values, reserved="plan")
        return args, kwargs

    @staticmethod
    def prepare_plan(graph, root_node, decoded, root_specs):
        registry = PlanBinding.reachable_node_functions(root_node)
        root_names = {spec.name for spec in root_specs}
        for entry in decoded["parameters"]:
            if entry["name"] not in root_names and not PlanBinding.has_var_keyword(root_node.fn):
                raise ValueError(f"unknown root input {entry['name']!r} in plan")
        for entry in decoded["nodes"]:
            if entry["kind"] == "gather":
                continue
            nf = registry.get(entry["name"])
            if nf is None:
                raise ValueError(f"unknown node {entry['name']!r} in plan")
            sig_names = {spec[0] for spec in PlanBinding.signature_param_specs(nf)}
            for param in entry.get("params", ()):
                if param["name"] not in sig_names and not PlanBinding.has_var_keyword(nf.fn):
                    raise ValueError(
                        f"unknown parameter {param['name']!r} on node {entry['name']!r} in plan"
                    )
        for entry in decoded["nodes"]:
            key = (entry["name"], tuple(entry["path"]), entry["instance"])
            graph._plan_entries[key] = entry

    @staticmethod
    def bind_inputs(fn, values, *, reserved):
        target = getattr(fn, "__wrapped__", fn)
        try:
            sig = inspect.signature(target)
        except (TypeError, ValueError):
            return (), dict(values)
        positional = []
        positional_names = set()
        kwargs = {}
        params = list(sig.parameters.values())
        for index, param in enumerate(params):
            name = param.name
            if param.kind in (param.VAR_POSITIONAL, param.VAR_KEYWORD):
                continue
            if name in values:
                if name == reserved:
                    positional.append(values[name])
                elif param.kind is param.KEYWORD_ONLY:
                    kwargs[name] = values[name]
                else:
                    prior_positional = any(
                        p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
                        for p in params[:index]
                    )
                    if param.kind is param.POSITIONAL_ONLY or (prior_positional and not kwargs):
                        positional.append(values[name])
                        positional_names.add(name)
                    else:
                        kwargs[name] = values[name]
            elif param.default is not inspect.Parameter.empty:
                if name == reserved:
                    positional.append(param.default)
                    positional_names.add(name)
                elif (
                    positional
                    and any(
                        p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
                        for p in params[:index]
                    )
                    and not kwargs
                ):
                    positional.append(param.default)
                    positional_names.add(name)
        if reserved in values:
            p = sig.parameters.get(reserved)
            if p is not None and p.kind in (p.KEYWORD_ONLY, p.VAR_POSITIONAL, p.VAR_KEYWORD):
                raise ValueError(
                    f"node parameter {reserved!r} must be positional to be driven by a plan"
                )
            if p is None:
                kwargs[reserved] = values[reserved]
        remaining = {
            key: value
            for key, value in values.items()
            if key != reserved and key not in kwargs and key not in positional_names
        }
        for key, value in remaining.items():
            if key in sig.parameters and sig.parameters[key].kind in (
                sig.parameters[key].POSITIONAL_OR_KEYWORD,
                sig.parameters[key].KEYWORD_ONLY,
            ):
                kwargs[key] = value
            elif any(p.kind is p.VAR_KEYWORD for p in params):
                kwargs[key] = value
            else:
                raise ValueError(f"unknown root input {key!r} in plan")
        try:
            sig.bind(*positional, **kwargs)
        except TypeError as exc:
            raise ValueError(f"invalid root inputs for plan: {exc}") from exc
        return tuple(positional), kwargs

    @staticmethod
    def reachable_node_functions(root_nf):
        found = {}
        seen_functions = set()
        seen_nodes = set()

        def visit_value(value):
            from ..execution.node import NodeFunction

            if isinstance(value, NodeFunction):
                visit_node(value)
            elif isinstance(value, dict):
                for item in value.values():
                    visit_value(item)
            elif isinstance(value, (list, tuple, set, frozenset)):
                for item in value:
                    visit_value(item)

        def visit_node(nf):
            if id(nf) in seen_nodes:
                return
            seen_nodes.add(id(nf))
            found.setdefault(nf.name, nf)
            visit_function(nf.fn)

        def visit_function(fn):
            if id(fn) in seen_functions:
                return
            seen_functions.add(id(fn))
            code = getattr(fn, "__code__", None)
            if code is None:
                return
            closure = getattr(fn, "__closure__", None) or ()
            for cell in closure:
                try:
                    visit_value(cell.cell_contents)
                except ValueError:
                    pass
            globs = getattr(fn, "__globals__", {})
            seen_codes = set()

            def visit_code(code_obj):
                if id(code_obj) in seen_codes:
                    return
                seen_codes.add(id(code_obj))
                for name in code_obj.co_names:
                    if name in globs:
                        visit_value(globs[name])
                for const in code_obj.co_consts:
                    if hasattr(const, "co_names"):
                        visit_code(const)

            visit_code(code)
            for default in getattr(fn, "__defaults__", ()) or ():
                visit_value(default)
            for default in (getattr(fn, "__kwdefaults__", None) or {}).values():
                visit_value(default)

        visit_node(root_nf)
        return found
