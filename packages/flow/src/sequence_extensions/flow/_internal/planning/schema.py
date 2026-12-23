"""Shared keys for the current flow-plan/4 override/exploration document."""

STRUCTURAL_SCHEMA = "flow-plan/4"
STRUCTURAL_PLAN_KEYS = (
    "schema",
    "root",
    "parameters",
    "overrides",
    "nodes",
    "edges",
    "returned",
)
STRUCTURAL_PARAM_REQUIRED = ("name", "type", "required", "read_only")
STRUCTURAL_PARAM_KEYS = (*STRUCTURAL_PARAM_REQUIRED, "default", "value", "reason")
STRUCTURAL_ROOT_KEYS = ("id", "name", "path", "instance", "auto_resolve", "policy")
STRUCTURAL_NODE_KEYS = (*STRUCTURAL_ROOT_KEYS[:2], "kind", *STRUCTURAL_ROOT_KEYS[2:], "params")
STRUCTURAL_EDGE_REQUIRED = ("from", "to", "param")
RETURNED_KEYS = ("from", "to")
OVERRIDE_IDENTITY_KEYS = ("name", "path", "instance")
OVERRIDE_KEYS = (*OVERRIDE_IDENTITY_KEYS, "params", "policy", "auto_resolve")
OVERRIDE_PARAM_KEYS = ("name", "value")
