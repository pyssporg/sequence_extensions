"""Effective node policy resolution from override, plan, declaration, and defaults."""

from __future__ import annotations

from .config.options import UNSET
from .policy import POLICY_DEFAULTS, POLICY_KEYS


class NodePolicy:
    """Resolve a node's effective policy and per-field sources."""

    @staticmethod
    def effective(node):
        defaults = dict(POLICY_DEFAULTS)
        values = {}
        sources = {}
        for field in POLICY_KEYS:
            if field in node._override_policy:
                values[field] = node._override_policy[field]
                sources[field] = "code"
            elif node._plan_policy is not None and field in node._plan_policy:
                values[field] = node._plan_policy[field]
                sources[field] = "plan"
            else:
                raw = node._declared_policy.get(field, UNSET)
                if raw is not UNSET:
                    values[field] = raw
                    sources[field] = "node"
                else:
                    values[field] = defaults[field]
                    sources[field] = "builtin"
        return values, sources

    @staticmethod
    def public_values(node):
        values, _sources = NodePolicy.effective(node)
        return {
            "retries": int(values["retries"]),
            "retry_delay_seconds": float(values["retry_delay_seconds"]),
            "timeout": None if values["timeout"] is None else float(values["timeout"]),
            "save_payloads": bool(values["save_payloads"]),
        }
