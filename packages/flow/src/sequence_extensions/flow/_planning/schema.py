"""Machine-readable JSON Schema for the ``flow-plan/3`` graph document."""

from __future__ import annotations

SCHEMA = "flow-plan/3"
PLAN_KEYS = ("schema", "parameters", "nodes", "edges")
PARAM_REQUIRED = ("name", "type", "required", "default")
PARAM_KEYS = (*PARAM_REQUIRED, "value", "read_only", "reason")
POLICY_KEYS = ("retries", "retry_delay_seconds", "timeout")
NODE_KEYS = (
    "id",
    "name",
    "kind",
    "path",
    "instance",
    "auto_resolve",
    "policy",
    "params",
)
EDGE_REQUIRED = ("from", "to")
EDGE_KEYS = (*EDGE_REQUIRED, "param")
_SCHEMA_ID = "https://github.com/pyssporg/sequence_extensions/schemas/flow-plan-3.schema.json"


def _param_schema() -> dict:
    return {
        "type": "object",
        "description": "One root or node parameter.",
        "required": list(PARAM_REQUIRED),
        "additionalProperties": False,
        "properties": {
            "name": {"type": "string"},
            "type": {"type": "string"},
            "required": {"type": "boolean"},
            "default": {},
            "value": {},
            "read_only": {"type": "boolean"},
            "reason": {"type": "string"},
        },
    }


def _policy_schema() -> dict:
    return {
        "type": "object",
        "description": "Concrete retry/backoff/timeout policy for one node.",
        "required": list(POLICY_KEYS),
        "additionalProperties": False,
        "properties": {
            "retries": {"type": "integer", "minimum": 0},
            "retry_delay_seconds": {"type": "number", "minimum": 0},
            "timeout": {"type": ["number", "null"], "exclusiveMinimum": 0},
        },
    }


def _node_schema() -> dict:
    return {
        "type": "object",
        "description": "One node occurrence in the graph document.",
        "required": list(NODE_KEYS),
        "additionalProperties": False,
        "properties": {
            "id": {"type": "integer", "minimum": 0},
            "name": {"type": "string"},
            "kind": {"type": "string", "enum": ["node", "gather"]},
            "path": {"type": "array", "items": {"type": "string"}},
            "instance": {"type": "integer", "minimum": 1},
            "auto_resolve": {"type": "boolean"},
            "policy": {"$ref": "#/$defs/policy"},
            "params": {"type": "array", "items": {"$ref": "#/$defs/param"}},
        },
    }


def _edge_schema() -> dict:
    return {
        "type": "object",
        "description": "A dependency edge from one node id to another.",
        "required": list(EDGE_REQUIRED),
        "additionalProperties": False,
        "properties": {
            "from": {"type": "integer", "minimum": 0},
            "to": {"type": "integer", "minimum": 0},
            "param": {"type": ["string", "null"]},
        },
    }


def plan_schema() -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": _SCHEMA_ID,
        "title": "sequence_extensions flow-plan/3",
        "description": "Strict flow-plan/3 graph document produced by FlowExecutor.export_plan().",
        "type": "object",
        "required": list(PLAN_KEYS),
        "additionalProperties": False,
        "properties": {
            "schema": {"const": SCHEMA},
            "parameters": {
                "type": "array",
                "items": {"$ref": "#/$defs/param"},
            },
            "nodes": {
                "type": "array",
                "items": {"$ref": "#/$defs/node"},
            },
            "edges": {
                "type": "array",
                "items": {"$ref": "#/$defs/edge"},
            },
        },
        "$defs": {
            "param": _param_schema(),
            "node": _node_schema(),
            "policy": _policy_schema(),
            "edge": _edge_schema(),
        },
    }
