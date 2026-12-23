"""Current root-input binding and DR-026 code synchronization."""

from __future__ import annotations

import copy
import inspect

from sequence_extensions.futures import RecursiveFuture

from ..config.options import OptionChecks
from ..graph import FlowNode
from ..params import ParamSpec
from .resolution import NodeResolver, PlanError


class RootBinding:
    """Bind root inputs to a plan and validate plan entries against the flow."""

    @staticmethod
    def root_inputs_from_plan(node, decoded):
        fn = node.fn
        parameters = RecursiveFuture.describe_parameters(fn)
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
        if parameters:
            sig_names = {item["name"] for item in parameters}
            unknown = set(values) - sig_names
            if unknown and not any(item["kind"] == "var_keyword" for item in parameters):
                raise ValueError(f"unknown root input(s) {sorted(unknown)} in plan")
        args, kwargs = RootBinding.bind_inputs(fn, values, reserved="plan")
        return args, kwargs

    @staticmethod
    def bind_inputs(fn, values, *, reserved):
        target = getattr(fn, "__wrapped__", fn)
        sig = OptionChecks.try_signature(target)
        if sig is None:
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


class StructuralBinding:
    """Display saved exploration; synchronize operations from current code."""

    @staticmethod
    def _key(entry):
        return entry["name"], tuple(entry["path"]), entry["instance"]

    @staticmethod
    def _identity(key):
        return f"{key[0]!r} path={key[1]!r} instance={key[2]}"

    @staticmethod
    def _stale(key, detail):
        raise PlanError(f"stale saved occurrence {StructuralBinding._identity(key)}: {detail}")

    @staticmethod
    def _display_specs(entries, dependencies, nodes):
        specs = []
        for entry in entries:
            edge = dependencies.get(entry["name"])
            dependency = nodes[edge["from"]] if edge is not None else None
            specs.append(
                ParamSpec(
                    entry["name"],
                    entry["type"],
                    entry["required"],
                    entry.get("default"),
                    "default" in entry,
                    value=entry.get("value"),
                    has_value="value" in entry,
                    dependency=dependency,
                    settable=not entry["read_only"],
                    read_only=entry["read_only"],
                    reason=entry.get("reason"),
                )
            )
        return specs

    @staticmethod
    def restore(graph, root, decoded, source):
        graph._structural_document = copy.deepcopy(source)
        graph._decoded_document = decoded
        graph._plan_parameters = decoded["parameters"]
        graph._original_parameters = copy.deepcopy(decoded["parameters"])
        graph._plan_overrides = {
            StructuralBinding._key(entry): entry for entry in decoded["overrides"]
        }
        graph._structural_restore = True
        root._specs = StructuralBinding._display_specs(decoded["parameters"], {}, {})
        root._plan_policy = dict(decoded["root"]["policy"])
        root._auto_resolve = decoded["root"]["auto_resolve"]
        nodes = {0: root}
        dependencies = {}
        for edge in decoded["edges"]:
            if edge["param"] is not None:
                dependencies.setdefault(edge["to"], {})[edge["param"]] = edge
        returned_targets = {edge["to"] for edge in decoded["returned"]}
        for entry in decoded["nodes"]:
            node = FlowNode(
                graph,
                name=entry["name"],
                path=tuple(entry["path"]),
                instance=entry["instance"],
                kind=entry["kind"],
                function=None,
                specs=StructuralBinding._display_specs(
                    entry["params"], dependencies.get(entry["id"], {}), nodes
                ),
                auto_resolve=entry["auto_resolve"],
            )
            node._plan_policy = dict(entry["policy"])
            node._structural_expanded = entry["id"] in returned_targets or entry["kind"] == "gather"
            if entry["kind"] == "gather":
                from ..execution.gather import Slot

                edges = [edge for edge in decoded["edges"] if edge["to"] == entry["id"]]
                node._gather_deps = [nodes[edge["from"]] for edge in edges]
                node._gather_template = [Slot(index) for index in range(len(edges))]
            nodes[entry["id"]] = node
            graph.add_node(node)
        for edge in decoded["returned"]:
            nodes[edge["to"]]._construct_return_refs = (nodes[edge["from"]],)
        return graph

    @staticmethod
    def export_document(graph):
        from .structural import StructuralPlanDocument

        if graph._structural_restore:
            if not graph._structural_dirty:
                return copy.deepcopy(graph._structural_document)
            return StructuralPlanDocument.encode_plan(graph._decoded_document)
        return StructuralPlanDocument.build_plan_document(graph)

    @staticmethod
    def record_override(graph, target, *, params=None, policy=None, auto_resolve=None):
        key = target.identity_key()
        entry = graph._plan_overrides.get(
            key, {"name": target.name, "path": list(target.path), "instance": target.instance}
        )
        if params:
            if target is graph._root:
                if graph._plan_parameters is not None:
                    parameters = {param["name"]: param for param in graph._plan_parameters}
                    for name, value in params.items():
                        if name not in parameters:
                            param = {
                                "name": name,
                                "type": "",
                                "required": False,
                                "read_only": False,
                                "value": value,
                            }
                            graph._plan_parameters.append(param)
                            parameters[name] = param
                        parameters[name]["value"] = value
            else:
                merged = {param["name"]: dict(param) for param in entry.get("params", ())}
                for name, value in params.items():
                    merged[name] = {"name": name, "value": value}
                entry["params"] = list(merged.values())
        if policy:
            entry["policy"] = {**entry.get("policy", {}), **policy}
        if auto_resolve is not None:
            entry["auto_resolve"] = auto_resolve
        if set(entry) - {"name", "path", "instance"}:
            graph._plan_overrides[key] = entry
        if graph._decoded_document is not None:
            graph._decoded_document["overrides"] = list(graph._plan_overrides.values())
            graph._structural_dirty = True
            graph._plan_synchronized = False

    @staticmethod
    def reset_override(graph, target):
        graph._plan_overrides.pop(target.identity_key(), None)
        if target is graph._root and graph._decoded_document is not None:
            parameters = copy.deepcopy(graph._original_parameters)
            graph._plan_parameters = parameters
            graph._decoded_document["parameters"] = parameters
            target._specs = StructuralBinding._display_specs(parameters, {}, {})
            target._call_args = ()
            target._call_kwargs = {}
            target._auto_resolve = bool(getattr(target._function, "auto_resolve", False))
            target._auto_overridden = False
            target._override_policy.clear()
            target._plan_policy = None
        if graph._decoded_document is not None:
            graph._decoded_document["overrides"] = list(graph._plan_overrides.values())
            graph._structural_dirty = True
            graph._plan_synchronized = False

    @staticmethod
    def _find(graph, key):
        try:
            return graph.find(key[0], path=key[1], instance=key[2])
        except ValueError:
            StructuralBinding._stale(key, "current code did not produce the exact identity")

    @staticmethod
    def synchronize(executor, graph, target=None, *, execute=False):
        from ..execution.node_future import NodeFuture
        from ..execution.session import ResolveSession

        decoded = graph._decoded_document
        nf = graph._root._function
        target = graph.lookup_target_node(target) if target is not None else None
        target_key = target.identity_key() if target is not None else None
        parameters = graph._plan_parameters
        original_parameters = graph._original_parameters
        overrides = graph._plan_overrides
        root_key = StructuralBinding._key(decoded["root"])
        if root_key != (nf.name, (nf.name,), 1):
            StructuralBinding._stale(root_key, "selected root code has a different identity")
        try:
            args, kwargs = RootBinding.root_inputs_from_plan(nf, {"parameters": parameters})
        except ValueError as exc:
            StructuralBinding._stale(graph._root.identity_key(), str(exc))
        root = NodeResolver.build_root_node(nf, args, kwargs)
        graph.__init__(root)
        root.graph = graph
        graph._decoded_document = decoded
        graph._plan_parameters = parameters
        graph._original_parameters = original_parameters
        graph._plan_overrides = overrides
        graph._plan_synchronized = True
        graph._structural_dirty = True
        root_override = overrides.get(root.identity_key())
        if root_override is not None:
            NodeResolver.apply_plan_entry(root, root_override)
        NodeResolver.register_plan_entries(
            graph,
            [entry for key, entry in overrides.items() if key != root.identity_key()],
        )
        NodeFuture.sync(root, force=True)
        if execute or target is None:
            return None, None, False

        session = ResolveSession(executor, graph)
        replayed = False
        entries = {0: decoded["root"], **{entry["id"]: entry for entry in decoded["nodes"]}}
        composers = []
        for edge in decoded["returned"]:
            composer = entries[edge["to"]]
            path = tuple(composer["path"])
            if path == tuple(target.path)[: len(path)]:
                composers.append((len(path), composer, entries[edge["from"]]))
        for _depth, composer, returned in sorted(composers, key=lambda item: item[0]):
            composer_key = StructuralBinding._key(composer)
            current = StructuralBinding._find(graph, composer_key)
            session._evaluate(current, set())
            actual = {item.identity_key() for item in current._construct_return_refs}
            returned_key = StructuralBinding._key(returned)
            if actual != {returned_key}:
                StructuralBinding._stale(
                    returned_key,
                    f"composer {StructuralBinding._identity(composer_key)} returned different work",
                )
            replayed = replayed or composer_key == target_key
        return session, StructuralBinding._find(graph, target_key), replayed
