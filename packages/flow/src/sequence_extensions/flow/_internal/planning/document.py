"""Shared JSON I/O and current-only flow-plan/4 document dispatch."""

from __future__ import annotations

import json
from pathlib import Path

from .schema import STRUCTURAL_SCHEMA


class PlanDocument:
    """Load, write, validate, and decode the current plan document."""

    @staticmethod
    def write_plan_document(document, path):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    @staticmethod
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

    @staticmethod
    def decode_plan(plan):
        document = PlanDocument.load_plan_document(plan)
        schema = document.get("schema")
        if schema != STRUCTURAL_SCHEMA:
            raise ValueError(f"unsupported plan schema {schema!r}; expected {STRUCTURAL_SCHEMA!r}")
        from .structural import StructuralPlanDocument

        validated = StructuralPlanDocument.validate_plan_document(document)
        return StructuralPlanDocument.decode_plan(validated)
