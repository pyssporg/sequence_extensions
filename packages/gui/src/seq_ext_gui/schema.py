"""Validate ``flow-plan/3`` documents against the engine's normative schema.

The engine owns the schema.  This module loads the checked-in artifact from
the installed ``sequence_extensions.schemas`` package and derives the form
metadata (parameters, policy fields, defaults) from that same artifact.  The
GUI declares no document model of its own.
"""

from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

SCHEMA_PACKAGE = "sequence_extensions.schemas"
SCHEMA_PATH = ("flow-plan-3.schema.json",)
_MAX_ERRORS = 5

_INSTALL_HINT = (
    "the installed sequence_extensions does not expose the flow-plan/3 JSON "
    "Schema; install a build that ships schemas/flow-plan-3.schema.json"
)


class PlanValidationError(ValueError):
    """A plan document does not satisfy the engine's ``flow-plan/3`` schema."""

    def __init__(self, errors: list[ValidationError]) -> None:
        self.errors = list(errors)
        super().__init__(_format_errors(self.errors))


def validate_plan(document: Any) -> None:
    """Raise :class:`PlanValidationError` unless *document* is a valid plan."""
    errors = sorted(
        _validator().iter_errors(document),
        key=lambda error: [str(part) for part in error.absolute_path],
    )
    if errors:
        raise PlanValidationError(errors)


def has_required_keys(document: Any) -> bool:
    """True when *document* carries every key a fully emitted plan carries.

    Partial seeds are a supported import format; they are validated only after
    the engine has re-planned them into a full document.  The required-key
    sets come from the published JSON Schema, not from a local model.
    """
    if not isinstance(document, dict):
        return False
    schema = _schema()
    if not set(schema.get("required", ())) <= document.keys():
        return False
    if not isinstance(document.get("parameters"), list):
        return False
    if not isinstance(document.get("nodes"), list):
        return False
    if not isinstance(document.get("edges"), list):
        return False
    param_required = set(schema["$defs"]["param"].get("required", ()))
    node_required = set(schema["$defs"]["node"].get("required", ()))
    policy_required = set(schema["$defs"]["policy"].get("required", ()))
    edge_required = set(schema["$defs"]["edge"].get("required", ()))

    if any(
        not isinstance(param, dict) or not param_required <= param.keys()
        for param in document["parameters"]
    ):
        return False
    for node in document["nodes"]:
        if not isinstance(node, dict) or not node_required <= node.keys():
            return False
        policy = node.get("policy")
        if not isinstance(policy, dict) or not policy_required <= policy.keys():
            return False
        params = node.get("params")
        if not isinstance(params, list):
            return False
        if any(
            not isinstance(param, dict) or not param_required <= param.keys() for param in params
        ):
            return False
    return all(
        isinstance(edge, dict) and edge_required <= edge.keys() for edge in document["edges"]
    )


@lru_cache(maxsize=1)
def schema_marker() -> str:
    """The schema marker from the published artifact."""
    return _schema()["properties"]["schema"]["const"]


@lru_cache(maxsize=1)
def _schema() -> dict[str, Any]:
    """Load the engine's schema artifact once."""
    artifact = _read_artifact()
    if artifact is None:
        raise RuntimeError(_INSTALL_HINT)
    return artifact


def _read_artifact() -> dict[str, Any] | None:
    """Return the checked-in schema artifact, or ``None`` when it is absent."""
    try:
        artifact = resources.files(SCHEMA_PACKAGE)
        for part in SCHEMA_PATH:
            artifact = artifact.joinpath(part)
        if not artifact.is_file():
            return None
        return json.loads(artifact.read_text(encoding="utf-8"))
    except (FileNotFoundError, ModuleNotFoundError, NotADirectoryError, OSError, TypeError):
        return None


def _form_fields(def_name: str) -> list[dict[str, Any]]:
    """Describe one schema ``$defs`` object as form fields, in schema order."""
    properties = _schema()["$defs"][def_name].get("properties", {})
    fields = []
    for name, spec in properties.items():
        types = spec.get("type")
        if isinstance(types, list):
            nullable = "null" in types
            kind = next((kind for kind in types if kind != "null"), None)
        else:
            nullable = False
            kind = types
        fields.append(
            {
                "name": name,
                "type": kind,
                "nullable": nullable,
                "minimum": spec.get("minimum"),
                "exclusiveMinimum": spec.get("exclusiveMinimum"),
            }
        )
    return fields


@lru_cache(maxsize=1)
def param_form() -> list[dict[str, Any]]:
    """Parameter form fields derived from the published ``$defs/param``."""
    return _form_fields("param")


@lru_cache(maxsize=1)
def policy_form() -> list[dict[str, Any]]:
    """Policy editor fields derived from the published ``$defs/policy``."""
    return _form_fields("policy")


@lru_cache(maxsize=1)
def policy_defaults() -> dict[str, Any]:
    """Derive concrete policy defaults from the published policy schema."""
    defaults: dict[str, Any] = {}
    for field in policy_form():
        if field["nullable"]:
            defaults[field["name"]] = None
        elif field["type"] == "integer":
            defaults[field["name"]] = int(field["minimum"] or 0)
        elif field["type"] == "number":
            defaults[field["name"]] = float(field["minimum"] or 0)
        elif field["type"] == "boolean":
            defaults[field["name"]] = False
        else:
            defaults[field["name"]] = None
    return defaults


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    """Lazily build and cache the one validator used for every check."""
    return Draft202012Validator(_schema())


def _format_errors(errors: list[ValidationError]) -> str:
    shown = errors[:_MAX_ERRORS]
    lines = [f"{_error_path(error)}: {error.message}" for error in shown]
    if len(errors) > len(shown):
        lines.append(f"... and {len(errors) - len(shown)} more error(s)")
    return "invalid flow-plan/3 document:\n" + "\n".join(lines)


def _error_path(error: ValidationError) -> str:
    parts = ["data"]
    for part in error.absolute_path:
        if isinstance(part, int):
            parts.append(f"[{part}]")
        else:
            parts.append(f".{part}")
    return "".join(parts)
