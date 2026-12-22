"""Single owner of node-policy fields, defaults, ranges, and schema shape."""

from __future__ import annotations

import math

from sequence_extensions.futures import AttemptPolicy

POLICY_RULES = {
    "retries": {"type": "integer", "minimum": 0},
    "retry_delay_seconds": {"type": "number", "minimum": 0},
    "timeout": {"type": "number", "exclusive_minimum": 0, "nullable": True},
    "save_payloads": {"type": "boolean", "optional": True},
}
POLICY_KEYS = tuple(POLICY_RULES)
POLICY_REQUIRED = tuple(
    field for field, rule in POLICY_RULES.items() if not rule.get("optional")
)
_ATTEMPT_DEFAULTS = AttemptPolicy()
POLICY_DEFAULTS = {
    "retries": _ATTEMPT_DEFAULTS.retries,
    "retry_delay_seconds": _ATTEMPT_DEFAULTS.retry_delay,
    "timeout": _ATTEMPT_DEFAULTS.timeout,
    "save_payloads": False,
}


def policy_properties() -> dict:
    """JSON Schema properties derived from the one policy rule table."""
    properties = {}
    for field, rule in POLICY_RULES.items():
        prop = {"type": ["number", "null"] if rule.get("nullable") else rule["type"]}
        if "minimum" in rule:
            prop["minimum"] = rule["minimum"]
        if "exclusive_minimum" in rule:
            prop["exclusiveMinimum"] = rule["exclusive_minimum"]
        properties[field] = prop
    return properties


def policy_violation(field: str, value) -> str | None:
    """Return the violated rule name for one policy value, or None.

    Plan-document validation maps the returned rule name to its error messages.
    """
    rule = POLICY_RULES[field]
    if value is None and rule.get("nullable"):
        return None
    if rule["type"] == "boolean":
        if not isinstance(value, bool):
            return "type"
        return None
    if rule["type"] == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            return "type"
    elif isinstance(value, bool) or not isinstance(value, (int, float)):
        return "type"
    if rule["type"] == "number" and not math.isfinite(value):
        return "finite"
    if "minimum" in rule and value < rule["minimum"]:
        return "minimum"
    if "exclusive_minimum" in rule and value <= rule["exclusive_minimum"]:
        return "exclusive_minimum"
    return None
