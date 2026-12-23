"""flow-plan/4 override/exploration documents and lossless value encoding."""

from __future__ import annotations

import base64
import copy
import json
import math
from pathlib import Path

from sequence_extensions.futures import RecursiveFuture

from ..policy import POLICY_KEYS, POLICY_REQUIRED, policy_violation
from .schema import (
    OVERRIDE_IDENTITY_KEYS,
    OVERRIDE_KEYS,
    OVERRIDE_PARAM_KEYS,
    RETURNED_KEYS,
    STRUCTURAL_EDGE_REQUIRED,
    STRUCTURAL_NODE_KEYS,
    STRUCTURAL_PARAM_KEYS,
    STRUCTURAL_PARAM_REQUIRED,
    STRUCTURAL_PLAN_KEYS,
    STRUCTURAL_ROOT_KEYS,
    STRUCTURAL_SCHEMA,
)


class ValueCodec:
    """Encode supported values without stringification, type collapse, or cycles."""

    _MARKER = "$flow"
    _MAX_SAFE_INT = 9007199254740991

    @classmethod
    def encode(cls, value, *, _seen=None):
        if value is None or isinstance(value, (str, bool)):
            return value
        if isinstance(value, int):
            if abs(value) <= cls._MAX_SAFE_INT:
                return value
            return {cls._MARKER: "int", "value": str(value)}
        if isinstance(value, float):
            return {cls._MARKER: "float", "value": repr(value)}
        if isinstance(value, Path):
            return {cls._MARKER: "path", "value": str(value)}
        if isinstance(value, (bytes, bytearray)):
            return {
                cls._MARKER: "bytes" if isinstance(value, bytes) else "bytearray",
                "value": base64.b64encode(bytes(value)).decode("ascii"),
            }
        if not isinstance(value, (list, tuple, dict, set, frozenset)):
            raise ValueError(f"unsupported plan value type {type(value).__name__!r}")
        if _seen is None:
            _seen = set()
        marker = id(value)
        if marker in _seen:
            raise ValueError("unsupported plan value: cyclic container")
        _seen.add(marker)
        try:
            if isinstance(value, (list, tuple)):
                return {
                    cls._MARKER: "list" if isinstance(value, list) else "tuple",
                    "items": [cls.encode(item, _seen=_seen) for item in value],
                }
            if isinstance(value, (set, frozenset)):
                items = [cls.encode(item, _seen=_seen) for item in value]
                items.sort(key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False))
                return {
                    cls._MARKER: "set" if isinstance(value, set) else "frozenset",
                    "items": items,
                }
            return {
                cls._MARKER: "dict",
                "items": [
                    [cls.encode(key, _seen=_seen), cls.encode(item, _seen=_seen)]
                    for key, item in value.items()
                ],
            }
        finally:
            _seen.discard(marker)

    @classmethod
    def decode(cls, value):
        if value is None or isinstance(value, (str, bool, int)):
            return value
        if isinstance(value, float):
            if not math.isfinite(value):
                raise ValueError("non-finite floats must use the typed float encoding")
            return value
        if not isinstance(value, dict):
            raise ValueError("encoded plan value must be a primitive or typed object")
        kind = value.get(cls._MARKER)
        if kind in ("path", "float", "int", "bytes", "bytearray"):
            if set(value) != {cls._MARKER, "value"} or not isinstance(value["value"], str):
                raise ValueError(f"invalid {kind!r} plan value encoding")
            raw = value["value"]
            if kind == "path":
                return Path(raw)
            if kind == "int":
                try:
                    return int(raw)
                except ValueError as exc:
                    raise ValueError("invalid typed integer value") from exc
            if kind == "float":
                try:
                    decoded_float = float(raw)
                except ValueError as exc:
                    raise ValueError("invalid typed float value") from exc
                if not math.isfinite(decoded_float) and raw not in ("nan", "inf", "-inf"):
                    raise ValueError("invalid typed float value")
                return decoded_float
            try:
                decoded = base64.b64decode(raw, validate=True)
            except ValueError as exc:
                raise ValueError("invalid base64 plan value") from exc
            return decoded if kind == "bytes" else bytearray(decoded)
        if kind in ("list", "tuple", "set", "frozenset"):
            if set(value) != {cls._MARKER, "items"} or not isinstance(value["items"], list):
                raise ValueError(f"invalid {kind!r} plan value encoding")
            items = [cls.decode(item) for item in value["items"]]
            if kind == "list":
                return items
            if kind == "tuple":
                return tuple(items)
            decoded = set(items) if kind == "set" else frozenset(items)
            if len(decoded) != len(items):
                raise ValueError("encoded set contains duplicate decoded values")
            return decoded
        if kind == "dict":
            if set(value) != {cls._MARKER, "items"} or not isinstance(value["items"], list):
                raise ValueError("invalid 'dict' plan value encoding")
            out = {}
            for pair in value["items"]:
                if not isinstance(pair, list) or len(pair) != 2:
                    raise ValueError("encoded dict entries must be key/value pairs")
                key = cls.decode(pair[0])
                item = cls.decode(pair[1])
                try:
                    if key in out:
                        raise ValueError("encoded dict contains duplicate decoded keys")
                    out[key] = item
                except TypeError as exc:
                    raise ValueError("encoded dict key is not hashable") from exc
            return out
        raise ValueError(f"unsupported plan value encoding {kind!r}")


class StructuralPlanDocument:
    """Validate and build override/exploration documents with cached view data."""

    @staticmethod
    def fail(message):
        raise ValueError(f"invalid plan document: {message}")

    @staticmethod
    def check_keys(obj, allowed, where, *, required=()):
        if not isinstance(obj, dict):
            StructuralPlanDocument.fail(f"{where} must be an object")
        unknown = set(obj) - set(allowed)
        if unknown:
            StructuralPlanDocument.fail(f"unknown setting(s) {sorted(unknown)} in {where}")
        missing = set(required) - set(obj)
        if missing:
            StructuralPlanDocument.fail(f"missing {sorted(missing)} in {where}")

    @staticmethod
    def _policy(policy, where, *, partial=False):
        StructuralPlanDocument.check_keys(policy, POLICY_KEYS, where)
        missing = set() if partial else set(POLICY_REQUIRED) - set(policy)
        if missing:
            StructuralPlanDocument.fail(f"missing {sorted(missing)} in {where}")
        for field in POLICY_KEYS:
            if field in policy and policy_violation(field, policy[field]) is not None:
                StructuralPlanDocument.fail(f"invalid {where}.{field}")

    @staticmethod
    def _param(entry, where):
        StructuralPlanDocument.check_keys(
            entry, STRUCTURAL_PARAM_KEYS, where, required=STRUCTURAL_PARAM_REQUIRED
        )
        if not isinstance(entry["name"], str) or not entry["name"]:
            StructuralPlanDocument.fail(f"{where}.name must be a non-empty string")
        if not isinstance(entry["type"], str):
            StructuralPlanDocument.fail(f"{where}.type must be a string")
        for field in ("required", "read_only"):
            if not isinstance(entry[field], bool):
                StructuralPlanDocument.fail(f"{where}.{field} must be a boolean")
        if "reason" in entry and not isinstance(entry["reason"], str):
            StructuralPlanDocument.fail(f"{where}.reason must be a string")

    @staticmethod
    def _integer(value, where, *, minimum=0):
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            StructuralPlanDocument.fail(f"{where} must be an integer >= {minimum}")

    @staticmethod
    def _identity(entry, where):
        if not isinstance(entry["name"], str) or not entry["name"]:
            StructuralPlanDocument.fail(f"{where}.name must be a non-empty string")
        if (
            not isinstance(entry["path"], list)
            or not entry["path"]
            or not all(isinstance(part, str) and part for part in entry["path"])
        ):
            StructuralPlanDocument.fail(f"{where}.path must be a list of non-empty strings")
        if (
            isinstance(entry["instance"], bool)
            or not isinstance(entry["instance"], int)
            or entry["instance"] < 1
        ):
            StructuralPlanDocument.fail(f"{where}.instance must be a positive integer")

    @staticmethod
    def validate_plan_document(document):
        StructuralPlanDocument.check_keys(
            document, STRUCTURAL_PLAN_KEYS, "document", required=STRUCTURAL_PLAN_KEYS
        )
        if document["schema"] != STRUCTURAL_SCHEMA:
            StructuralPlanDocument.fail(f"schema must be {STRUCTURAL_SCHEMA!r}")
        root = document["root"]
        StructuralPlanDocument.check_keys(
            root, STRUCTURAL_ROOT_KEYS, "root", required=STRUCTURAL_ROOT_KEYS
        )
        StructuralPlanDocument._integer(root["id"], "root.id")
        StructuralPlanDocument._identity(root, "root")
        if root["id"] != 0 or root["path"] != [root["name"]] or root["instance"] != 1:
            StructuralPlanDocument.fail("root must have id 0, path [name], and instance 1")
        if not isinstance(root["auto_resolve"], bool):
            StructuralPlanDocument.fail("root.auto_resolve must be a boolean")
        StructuralPlanDocument._policy(root["policy"], "root.policy")

        if not isinstance(document["parameters"], list):
            StructuralPlanDocument.fail("parameters must be a list")
        root_names = set()
        for index, entry in enumerate(document["parameters"]):
            where = f"parameters[{index}]"
            StructuralPlanDocument._param(entry, where)
            if entry["name"] in root_names:
                StructuralPlanDocument.fail(f"duplicate root parameter {entry['name']!r}")
            root_names.add(entry["name"])
            if "value" not in entry:
                StructuralPlanDocument.fail(f"missing ['value'] in {where}")
            if entry["required"] and entry["value"] is None:
                StructuralPlanDocument.fail(f"required parameter {entry['name']!r} cannot be None")

        if not isinstance(document["overrides"], list):
            StructuralPlanDocument.fail("overrides must be a list")
        override_identities = set()
        for index, entry in enumerate(document["overrides"]):
            where = f"overrides[{index}]"
            StructuralPlanDocument.check_keys(
                entry, OVERRIDE_KEYS, where, required=OVERRIDE_IDENTITY_KEYS
            )
            StructuralPlanDocument._identity(entry, where)
            identity = (entry["name"], tuple(entry["path"]), entry["instance"])
            if identity in override_identities:
                StructuralPlanDocument.fail(f"duplicate override identity {identity!r}")
            override_identities.add(identity)
            params = entry.get("params", [])
            if not isinstance(params, list):
                StructuralPlanDocument.fail(f"{where}.params must be a list")
            names = set()
            for param in params:
                StructuralPlanDocument.check_keys(
                    param, OVERRIDE_PARAM_KEYS, where, required=OVERRIDE_PARAM_KEYS
                )
                if not isinstance(param["name"], str) or not param["name"]:
                    StructuralPlanDocument.fail(f"{where} override parameter needs a name")
                if param["name"] in names:
                    StructuralPlanDocument.fail(f"duplicate override parameter {param['name']!r}")
                names.add(param["name"])
            if "policy" in entry:
                StructuralPlanDocument._policy(entry["policy"], f"{where}.policy", partial=True)
            if "auto_resolve" in entry and not isinstance(entry["auto_resolve"], bool):
                StructuralPlanDocument.fail(f"{where}.auto_resolve must be a boolean")

        by_id = {0: root}
        identities = {(root["name"], tuple(root["path"]), 1)}
        if not isinstance(document["nodes"], list):
            StructuralPlanDocument.fail("nodes must be a list")
        for index, entry in enumerate(document["nodes"], 1):
            where = f"nodes[{index - 1}]"
            StructuralPlanDocument.check_keys(
                entry, STRUCTURAL_NODE_KEYS, where, required=STRUCTURAL_NODE_KEYS
            )
            StructuralPlanDocument._integer(entry["id"], f"{where}.id", minimum=1)
            if entry["id"] != index:
                StructuralPlanDocument.fail(f"{where}.id must equal deterministic id {index}")
            if entry["kind"] not in ("node", "gather"):
                StructuralPlanDocument.fail(f"{where}.kind must be 'node' or 'gather'")
            StructuralPlanDocument._identity(entry, where)
            if entry["path"][-1] != entry["name"]:
                StructuralPlanDocument.fail(f"{where} identity does not match its path")
            if not isinstance(entry["auto_resolve"], bool):
                StructuralPlanDocument.fail(f"{where}.auto_resolve must be a boolean")
            StructuralPlanDocument._policy(entry["policy"], f"{where}.policy")
            if not isinstance(entry["params"], list):
                StructuralPlanDocument.fail(f"{where}.params must be a list")
            for pindex, param in enumerate(entry["params"]):
                StructuralPlanDocument._param(param, f"{where}.params[{pindex}]")
            identity = (entry["name"], tuple(entry["path"]), entry["instance"])
            if identity in identities:
                StructuralPlanDocument.fail(f"duplicate occurrence identity {identity!r}")
            identities.add(identity)
            by_id[entry["id"]] = entry

        argument_edges = {}
        ordered_edges = []
        if not isinstance(document["edges"], list):
            StructuralPlanDocument.fail("edges must be a list")
        for index, edge in enumerate(document["edges"]):
            where = f"edges[{index}]"
            StructuralPlanDocument.check_keys(
                edge, STRUCTURAL_EDGE_REQUIRED, where, required=STRUCTURAL_EDGE_REQUIRED
            )
            for key in ("from", "to"):
                StructuralPlanDocument._integer(edge[key], f"{where}.{key}")
                if edge[key] not in by_id:
                    StructuralPlanDocument.fail(
                        f"{where}.{key} references unknown node id {edge[key]}"
                    )
            if edge["from"] >= edge["to"]:
                StructuralPlanDocument.fail(
                    f"{where} must point forward in deterministic node order"
                )
            target = by_id[edge["to"]]
            if target["kind"] == "gather":
                if edge["param"] is not None:
                    StructuralPlanDocument.fail(f"{where}.param must be null for gather")
            else:
                if not isinstance(edge["param"], str) or not edge["param"]:
                    StructuralPlanDocument.fail(f"{where}.param must be a non-empty string")
                key = (edge["to"], edge["param"])
                if key in argument_edges:
                    StructuralPlanDocument.fail(f"duplicate argument edge for {key!r}")
                argument_edges[key] = edge
            ordered_edges.append((edge["from"], edge["to"]))

        for entry in document["nodes"]:
            if entry["kind"] == "gather":
                if entry["params"]:
                    StructuralPlanDocument.fail("gather occurrences must have empty params")
                continue
            names = {param["name"] for param in entry["params"]}
            supplied = {param for target, param in argument_edges if target == entry["id"]}
            if supplied - names:
                StructuralPlanDocument.fail(
                    f"edges reference unknown parameter on node {entry['id']}"
                )
            for param in entry["params"]:
                edge = argument_edges.get((entry["id"], param["name"]))
                if edge is None and "value" not in param:
                    StructuralPlanDocument.fail(f"missing cached value for {param['name']!r}")
                if edge is not None and "value" in param:
                    StructuralPlanDocument.fail("dependency parameters cannot carry cached values")

        returned_targets = set()
        if not isinstance(document["returned"], list):
            StructuralPlanDocument.fail("returned must be a list")
        for index, edge in enumerate(document["returned"]):
            where = f"returned[{index}]"
            StructuralPlanDocument.check_keys(edge, RETURNED_KEYS, where, required=RETURNED_KEYS)
            for key in ("from", "to"):
                StructuralPlanDocument._integer(edge[key], f"{where}.{key}")
                if edge[key] not in by_id:
                    StructuralPlanDocument.fail(
                        f"{where}.{key} references unknown node id {edge[key]}"
                    )
            if by_id[edge["to"]].get("kind") == "gather":
                StructuralPlanDocument.fail("gather cannot be an explored composer")
            if edge["to"] in returned_targets:
                StructuralPlanDocument.fail(
                    f"multiple returned relationships for node {edge['to']}"
                )
            returned_targets.add(edge["to"])
            ordered_edges.append((edge["from"], edge["to"]))

        adjacency = {node_id: [] for node_id in by_id}
        for source, target in ordered_edges:
            adjacency[source].append(target)
        visiting = set()
        visited = set()

        def visit(node_id):
            if node_id in visiting:
                StructuralPlanDocument.fail("graph contains a cycle")
            if node_id in visited:
                return
            visiting.add(node_id)
            for target in adjacency[node_id]:
                visit(target)
            visiting.discard(node_id)
            visited.add(node_id)

        for node_id in by_id:
            visit(node_id)
        return document

    @staticmethod
    def _value_entries(document):
        yield from document["parameters"]
        for entry in document["nodes"]:
            yield from entry["params"]
        for entry in document["overrides"]:
            yield from entry.get("params", ())

    @staticmethod
    def decode_plan(document):
        out = copy.deepcopy(document)
        for entry in StructuralPlanDocument._value_entries(out):
            for field in ("default", "value"):
                if field in entry:
                    entry[field] = ValueCodec.decode(entry[field])
        return out

    @staticmethod
    def encode_plan(document):
        out = copy.deepcopy(document)
        for entry in StructuralPlanDocument._value_entries(out):
            for field in ("default", "value"):
                if field in entry:
                    entry[field] = ValueCodec.encode(entry[field])
        return out

    @staticmethod
    def _param_entry(spec):
        entry = {
            "name": spec.name,
            "type": spec.type,
            "required": bool(spec.required),
            "read_only": bool(spec.read_only),
        }
        if spec.has_default:
            entry["default"] = ValueCodec.encode(spec.default)
        if spec.reason:
            entry["reason"] = spec.reason
        if spec.dependency is None:
            if not spec.has_value:
                StructuralPlanDocument.fail(f"missing cached value for parameter {spec.name!r}")
            entry["value"] = ValueCodec.encode(spec.value)
        return entry

    @staticmethod
    def _override_entry(entry):
        out = {"name": entry["name"], "path": list(entry["path"]), "instance": entry["instance"]}
        if entry.get("params"):
            out["params"] = [
                {"name": param["name"], "value": ValueCodec.encode(param["value"])}
                for param in entry["params"]
            ]
        if entry.get("policy"):
            out["policy"] = dict(entry["policy"])
        if "auto_resolve" in entry:
            out["auto_resolve"] = entry["auto_resolve"]
        return out

    @staticmethod
    def _check_gather(node):
        from ..execution.gather import Slot

        template = node._gather_template
        if not isinstance(template, list) or len(template) != len(node._gather_deps):
            StructuralPlanDocument.fail("unsupported gather template")
        if any(
            not isinstance(item, Slot) or item.index != index for index, item in enumerate(template)
        ):
            StructuralPlanDocument.fail("unsupported gather template")

    @staticmethod
    def _check_callable(node):
        if node._function is None:
            return
        records = RecursiveFuture.describe_parameters(node._function.fn)
        if any(item["kind"] in {"var_positional", "var_keyword"} for item in records):
            StructuralPlanDocument.fail(
                f"unsupported structural signature for {node.name!r}: "
                "variadic parameters are not portable"
            )

    @staticmethod
    def _explicit_overrides(graph):
        merged = {key: copy.deepcopy(entry) for key, entry in graph._plan_overrides.items()}
        for current in graph.nodes[1:]:
            key = current.identity_key()
            params = {}
            for spec in current._specs:
                if spec.dependency is None and spec.overridden and spec.has_value:
                    params[spec.name] = {"name": spec.name, "value": spec.value}
            policy = {**(current._plan_policy or {}), **current._override_policy}
            if not params and not policy and not current._auto_overridden:
                continue
            entry = merged.setdefault(
                key,
                {"name": current.name, "path": list(current.path), "instance": current.instance},
            )
            if params:
                merged_params = {param["name"]: dict(param) for param in entry.get("params", ())}
                merged_params.update(params)
                entry["params"] = list(merged_params.values())
            if policy:
                entry["policy"] = {**entry.get("policy", {}), **policy}
            if current._auto_overridden:
                entry["auto_resolve"] = current.auto_resolve
        return [StructuralPlanDocument._override_entry(entry) for entry in merged.values()]

    @staticmethod
    def build_plan_document(graph):
        root = graph._root
        StructuralPlanDocument._check_callable(root)
        document = {
            "schema": STRUCTURAL_SCHEMA,
            "root": {
                "id": 0,
                "name": root.name,
                "path": list(root.path),
                "instance": root.instance,
                "auto_resolve": root.auto_resolve,
                "policy": root.policy,
            },
            "parameters": [StructuralPlanDocument._param_entry(spec) for spec in root._specs],
            "overrides": StructuralPlanDocument._explicit_overrides(graph),
            "nodes": [],
            "edges": [],
            "returned": [],
        }
        ids = {id(node): index for index, node in enumerate(graph.nodes)}
        for index, current in enumerate(graph.nodes):
            StructuralPlanDocument._check_callable(current)
            if current._structural_unsupported_return:
                StructuralPlanDocument.fail(f"unsupported returned structure on {current.name!r}")
            if current is not root:
                if current._kind == "gather":
                    StructuralPlanDocument._check_gather(current)
                document["nodes"].append(
                    {
                        "id": index,
                        "name": current.name,
                        "kind": current._kind,
                        "path": list(current.path),
                        "instance": current.instance,
                        "auto_resolve": current.auto_resolve,
                        "policy": current.policy,
                        "params": [
                            StructuralPlanDocument._param_entry(spec) for spec in current._specs
                        ]
                        if current._kind != "gather"
                        else [],
                    }
                )
            for dependency, param in current.dependency_param_pairs():
                if id(dependency) not in ids:
                    StructuralPlanDocument.fail("dependency is not a known flow occurrence")
                document["edges"].append({"from": ids[id(dependency)], "to": index, "param": param})
            for returned in current._construct_return_refs:
                if id(returned) not in ids:
                    StructuralPlanDocument.fail("returned work is not a known flow occurrence")
                document["returned"].append({"from": ids[id(returned)], "to": index})
        return StructuralPlanDocument.validate_plan_document(document)
