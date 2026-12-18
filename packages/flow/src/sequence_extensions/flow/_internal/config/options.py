"""Internal option and signature helpers for the flow engine."""

from __future__ import annotations

import inspect
import math

from ..policy import POLICY_KEYS, POLICY_RULES

DEFAULT_LOG_DIR = "runs"
DEFAULT_MAX_WORKERS = 16


class Unset:
    __slots__ = ()

    def __repr__(self) -> str:
        return "UNSET"

    def __reduce__(self):
        return (get_unset, ())

    @staticmethod
    def get_unset() -> Unset:
        return UNSET


UNSET = Unset()
get_unset = Unset.get_unset


class OptionChecks:
    """Validation and signature introspection shared by option consumers."""

    @staticmethod
    def check_int(value, name: str, *, minimum: int | None = None) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must be an integer, got {value!r}")
        if minimum is not None and value < minimum:
            raise ValueError(f"{name} must be >= {minimum}, got {value}")

    @staticmethod
    def check_number(value, name: str, *, minimum=None) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number, got {value!r}")
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite, got {value!r}")
        if minimum is not None and value < minimum:
            raise ValueError(f"{name} must be >= {minimum}, got {value}")

    @staticmethod
    def check_bool(value, name: str) -> None:
        if not isinstance(value, bool):
            raise ValueError(f"{name} must be true or false, got {value!r}")

    @staticmethod
    def check_str(value, name: str) -> None:
        if not isinstance(value, str) or not value:
            raise ValueError(f"{name} must be a non-empty string, got {value!r}")

    @staticmethod
    def validate_node_policy(
        retries=UNSET, retry_delay_seconds=UNSET, timeout=UNSET, save_payloads=UNSET
    ) -> None:
        values = {
            "retries": retries,
            "retry_delay_seconds": retry_delay_seconds,
            "timeout": timeout,
            "save_payloads": save_payloads,
        }
        for field in POLICY_KEYS:
            value = values[field]
            if value is UNSET:
                continue
            rule = POLICY_RULES[field]
            if value is None and rule.get("nullable"):
                continue
            if rule["type"] == "boolean":
                OptionChecks.check_bool(value, field)
            elif rule["type"] == "integer":
                OptionChecks.check_int(value, field, minimum=rule.get("minimum"))
            else:
                OptionChecks.check_number(value, field, minimum=rule.get("minimum"))
                if "exclusive_minimum" in rule and value <= rule["exclusive_minimum"]:
                    raise ValueError(
                        f"{field} must be > {rule['exclusive_minimum']}, got {value}"
                    )

    @staticmethod
    def try_signature(fn):
        try:
            return inspect.signature(fn)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def signature_parameters(sig) -> list[tuple[str, inspect.Parameter, str]]:
        out = []
        for name, p in sig.parameters.items():
            if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
                continue
            annotation = p.annotation
            ann = (
                getattr(annotation, "__name__", str(annotation))
                if annotation is not inspect.Parameter.empty
                else ""
            )
            out.append((name, p, ann))
        return out
