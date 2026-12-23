"""Validate only current ``flow-plan/4`` override-and-exploration documents.

The engine owns the document model. This module loads its installed v4 artifact
and derives form metadata from it. No parallel GUI model, version dispatch,
normalization, or defaults are provided.
"""

from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

SCHEMA_PACKAGE = "sequence_extensions.schemas"
CURRENT_SCHEMA = "flow-plan/4"
SCHEMA_FILE = "flow-plan-4.schema.json"
_MAX_ERRORS = 5


class PlanValidationError(ValueError):
    """A document does not satisfy the engine schema selected by its marker."""

    def __init__(self, errors: list[ValidationError], version: str) -> None:
        self.errors = list(errors)
        super().__init__(_format_errors(self.errors, version))


def validate_plan(document: Any) -> None:
    """Raise :class:`PlanValidationError` unless *document* matches current v4."""
    errors = sorted(
        _validator().iter_errors(document),
        key=lambda error: [str(part) for part in error.absolute_path],
    )
    if errors:
        raise PlanValidationError(errors, CURRENT_SCHEMA)


@lru_cache(maxsize=1)
def schema_marker() -> str:
    """Return the current schema marker from the published artifact."""
    return _schema()["properties"]["schema"]["const"]


@lru_cache(maxsize=1)
def _schema() -> dict[str, Any]:
    """Load the current engine schema artifact."""
    artifact = _read_artifact()
    if artifact is None:
        raise RuntimeError(
            f"the installed sequence_extensions does not expose the {CURRENT_SCHEMA} JSON "
            f"Schema; install a build that ships schemas/{SCHEMA_FILE}"
        )
    return artifact


def _read_artifact() -> dict[str, Any] | None:
    """Return the current checked-in artifact, or ``None`` when absent."""
    try:
        artifact = resources.files(SCHEMA_PACKAGE).joinpath(SCHEMA_FILE)
        if not artifact.is_file():
            return None
        return json.loads(artifact.read_text(encoding="utf-8"))
    except (FileNotFoundError, ModuleNotFoundError, NotADirectoryError, OSError, TypeError):
        return None


def _form_fields(def_name: str) -> list[dict[str, Any]]:
    """Describe one current-schema ``$defs`` object as ordered form fields."""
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
    """Return parameter form fields from the current published schema."""
    return _form_fields("param")


@lru_cache(maxsize=1)
def policy_form() -> list[dict[str, Any]]:
    """Return policy editor fields from the current published schema."""
    return _form_fields("policy")


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    """Build and cache the current document validator."""
    return Draft202012Validator(_schema())


def _format_errors(errors: list[ValidationError], version: str) -> str:
    shown = errors[:_MAX_ERRORS]
    lines = [f"{_error_path(error)}: {error.message}" for error in shown]
    if len(errors) > len(shown):
        lines.append(f"... and {len(errors) - len(shown)} more error(s)")
    return f"invalid {version} document:\n" + "\n".join(lines)


def _error_path(error: ValidationError) -> str:
    parts = ["data"]
    for part in error.absolute_path:
        if isinstance(part, int):
            parts.append(f"[{part}]")
        else:
            parts.append(f".{part}")
    return "".join(parts)
