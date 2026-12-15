"""flow-plan/3 graph document: export, strict validation, and loading helpers."""

from __future__ import annotations

import json
from pathlib import Path

from .._recording.serialize import jsonable
from .schema import (
    EDGE_KEYS,
    EDGE_REQUIRED,
    NODE_KEYS,
    PARAM_KEYS,
    PARAM_REQUIRED,
    PLAN_KEYS,
    POLICY_KEYS,
    SCHEMA,
)

_PLAN_KEYS = set(PLAN_KEYS)
_PARAM_KEYS = set(PARAM_KEYS)
_NODE_KEYS = set(NODE_KEYS)
_POLICY_KEYS = set(POLICY_KEYS)
_EDGE_KEYS = set(EDGE_KEYS)
_PARAM_REQUIRED = set(PARAM_REQUIRED)
_EDGE_REQUIRED = set(EDGE_REQUIRED)


def _param_entry(spec, *, values, node):
    entry = {
        "name": spec.name,
        "type": spec.type,
        "required": bool(spec.required),
        "default": jsonable(spec.default) if spec.has_default else None,
    }
    if node and spec.dependency is not None:
        entry["read_only"] = True
        entry["reason"] = "supplied by another step"
        return entry
    if spec.read_only:
        entry["read_only"] = True
        if spec.reason:
            entry["reason"] = spec.reason
    if (values or not node) and spec.has_value:
        entry["value"] = jsonable(spec.value)
    return entry


def build_plan_document(graph, *, values=False):
    """Build the flow-plan/3 document for ``graph``."""
    root = graph._root
    doc = {
        "schema": SCHEMA,
        "parameters": [
            _param_entry(spec, values=values, node=False) for spec in root._specs
        ]
        if root is not None
        else [],
        "nodes": [],
        "edges": [],
    }
    export_nodes = [node for node in graph.nodes if node is not root]
    ids = {id(node): index for index, node in enumerate(export_nodes)}
    for index, node in enumerate(export_nodes):
        policy = node.policy
        entry = {
            "id": index,
            "name": node.name,
            "kind": "gather" if node._kind == "gather" else "node",
            "path": list(node.path),
            "instance": node.instance,
            "auto_resolve": bool(node.auto_resolve),
            "policy": {
                "retries": policy["retries"],
                "retry_delay_seconds": policy["retry_delay_seconds"],
                "timeout": policy["timeout"],
            },
            "params": [
                _param_entry(spec, values=values, node=True)
                for spec in node._specs
            ]
            if node._kind != "gather"
            else [],
        }
        doc["nodes"].append(entry)
        for dep, param in node._dependency_param_pairs():
            dep_id = ids.get(id(dep))
            if dep_id is None:
                continue
            edge = {"from": dep_id, "to": index}
            if param is not None:
                edge["param"] = param
            doc["edges"].append(edge)
    return doc


def write_plan_document(document, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def load_plan_document(plan):
    if isinstance(plan, dict):
        return plan
    if isinstance(plan, (str, Path)):
        path = Path(plan)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise ValueError(f"cannot read plan document {plan!r}: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise ValueError(f"plan document is not valid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("plan document must be a JSON object")
        return data
    raise TypeError(f"plan must be a document dict or a path, got {plan!r}")


def _fail(message):
    raise ValueError(f"invalid plan document: {message}")


def _check_keys(obj, allowed, where):
    if not isinstance(obj, dict):
        _fail(f"{where} must be an object")
    unknown = set(obj) - allowed
    if unknown:
        _fail(f"unknown setting(s) {sorted(unknown)} in {where}")
    return obj


def _check_param(entry, where):
    _check_keys(entry, _PARAM_KEYS, where)
    missing = _PARAM_REQUIRED - set(entry)
    if missing:
        _fail(f"missing {sorted(missing)} in {where}")
    if not isinstance(entry["name"], str) or not entry["name"]:
        _fail(f"{where}.name must be a non-empty string")
    if not isinstance(entry["type"], str):
        _fail(f"{where}.type must be a string")
    if not isinstance(entry["required"], bool):
        _fail(f"{where}.required must be a boolean")
    if "read_only" in entry and not isinstance(entry["read_only"], bool):
        _fail(f"{where}.read_only must be a boolean")
    if "reason" in entry and not isinstance(entry["reason"], str):
        _fail(f"{where}.reason must be a string")


def _check_number(value, where, *, minimum=None, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail(f"{where} must be a number")
    if value != value or value in (float("inf"), float("-inf")):
        _fail(f"{where} must be finite")
    if positive:
        if value <= 0:
            _fail(f"{where} must be > 0")
    elif minimum is not None and value < minimum:
        _fail(f"{where} must be >= {minimum}")


def validate_plan_document(document):
    """Strictly validate a flow-plan/3 document; return it."""
    _check_keys(document, _PLAN_KEYS, "document")
    missing = _PLAN_KEYS - set(document)
    if missing:
        _fail(f"missing {sorted(missing)}")
    if document["schema"] != SCHEMA:
        _fail(f"schema must be {SCHEMA!r}, got {document['schema']!r}")
    if not isinstance(document["parameters"], list):
        _fail("parameters must be a list")
    for index, entry in enumerate(document["parameters"]):
        _check_param(entry, f"parameters[{index}]")
    if not isinstance(document["nodes"], list):
        _fail("nodes must be a list")
    node_ids = set()
    for index, entry in enumerate(document["nodes"]):
        where = f"nodes[{index}]"
        _check_keys(entry, _NODE_KEYS, where)
        if _NODE_KEYS - set(entry):
            _fail(f"missing {sorted(_NODE_KEYS - set(entry))} in {where}")
        if isinstance(entry["id"], bool) or not isinstance(entry["id"], int) or entry["id"] < 0:
            _fail(f"{where}.id must be a non-negative integer")
        if entry["id"] in node_ids:
            _fail(f"duplicate node id {entry['id']}")
        node_ids.add(entry["id"])
        if not isinstance(entry["name"], str) or not entry["name"]:
            _fail(f"{where}.name must be a non-empty string")
        if entry["kind"] not in ("node", "gather"):
            _fail(f"{where}.kind must be 'node' or 'gather'")
        if not isinstance(entry["path"], list) or not all(
            isinstance(part, str) for part in entry["path"]
        ):
            _fail(f"{where}.path must be a list of strings")
        if (
            isinstance(entry["instance"], bool)
            or not isinstance(entry["instance"], int)
            or entry["instance"] < 1
        ):
            _fail(f"{where}.instance must be a positive integer")
        if not isinstance(entry["auto_resolve"], bool):
            _fail(f"{where}.auto_resolve must be a boolean")
        policy = entry["policy"]
        _check_keys(policy, _POLICY_KEYS, f"{where}.policy")
        if _POLICY_KEYS - set(policy):
            _fail(f"missing {sorted(_POLICY_KEYS - set(policy))} in {where}.policy")
        if (
            isinstance(policy["retries"], bool)
            or not isinstance(policy["retries"], int)
            or policy["retries"] < 0
        ):
            _fail(f"{where}.policy.retries must be a non-negative integer")
        _check_number(
            policy["retry_delay_seconds"], f"{where}.policy.retry_delay_seconds", minimum=0
        )
        if policy["timeout"] is not None:
            _check_number(policy["timeout"], f"{where}.policy.timeout", positive=True)
        if not isinstance(entry["params"], list):
            _fail(f"{where}.params must be a list")
        for pindex, param in enumerate(entry["params"]):
            _check_param(param, f"{where}.params[{pindex}]")
    if not isinstance(document["edges"], list):
        _fail("edges must be a list")
    for index, edge in enumerate(document["edges"]):
        where = f"edges[{index}]"
        _check_keys(edge, _EDGE_KEYS, where)
        if _EDGE_REQUIRED - set(edge):
            _fail(f"missing {sorted(_EDGE_REQUIRED - set(edge))} in {where}")
        for key in ("from", "to"):
            if isinstance(edge[key], bool) or not isinstance(edge[key], int):
                _fail(f"{where}.{key} must be an integer")
            if edge[key] not in node_ids:
                _fail(f"{where}.{key} references unknown node id {edge[key]}")
        if "param" in edge and edge["param"] is not None and not isinstance(edge["param"], str):
            _fail(f"{where}.param must be a string or null")
    return document


def decode_value(value, type_name):
    """Decode a jsonable Path object back to ``Path`` when the type says so."""
    type_name = type_name if isinstance(type_name, str) else ""
    if isinstance(value, dict) and "path" in value and "sha256" in value:
        if type_name.endswith("Path") or not type_name:
            return Path(value["path"])
    return value


def decode_plan(document):
    """Return a deep copy of a validated plan with Path values decoded."""
    out = json.loads(json.dumps(document))
    for entry in out["parameters"]:
        type_name = entry.get("type")
        if "default" in entry:
            entry["default"] = decode_value(entry["default"], type_name)
        if "value" in entry:
            entry["value"] = decode_value(entry["value"], type_name)
    for entry in out["nodes"]:
        for param in entry.get("params", ()):
            type_name = param.get("type")
            if "default" in param:
                param["default"] = decode_value(param["default"], type_name)
            if "value" in param:
                param["value"] = decode_value(param["value"], type_name)
    return out
