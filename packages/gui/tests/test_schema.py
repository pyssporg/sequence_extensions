"""Tests for validating plan documents against the engine's JSON Schema."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from seq_ext_gui import schema
from seq_ext_gui.contracts import WorkerResult
from seq_ext_gui.schema import PlanValidationError, validate_plan


def _invalid(document: dict[str, Any]) -> str:
    with pytest.raises(PlanValidationError) as caught:
        validate_plan(document)
    return str(caught.value)


def test_a_valid_engine_plan_passes(sample_plan: dict[str, Any]) -> None:
    assert "editable" not in sample_plan["parameters"][0]
    validate_plan(sample_plan)


def test_wrong_schema_const_is_rejected(sample_plan: dict[str, Any]) -> None:
    document = copy.deepcopy(sample_plan)
    document["schema"] = "flow-plan/2"

    message = _invalid(document)

    assert "data.schema" in message
    assert "flow-plan/4" in message


def test_missing_required_key_is_rejected(sample_plan: dict[str, Any]) -> None:
    document = copy.deepcopy(sample_plan)
    del document["nodes"]

    message = _invalid(document)

    assert "nodes" in message
    assert "required" in message


def test_unknown_node_key_is_rejected(sample_plan: dict[str, Any]) -> None:
    document = copy.deepcopy(sample_plan)
    document["nodes"][0]["bogus"] = 1

    message = _invalid(document)

    assert "data.nodes[0]" in message
    assert "bogus" in message


def test_error_message_names_the_offending_path(sample_plan: dict[str, Any]) -> None:
    document = copy.deepcopy(sample_plan)
    document["nodes"][0]["policy"]["retries"] = -1

    message = _invalid(document)

    assert "data.nodes[0].policy.retries: -1 is less than the minimum of 0" in message


def test_missing_artifact_is_reported_with_the_install_hint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(schema, "_read_artifact", lambda *_: None)

    try:
        schema._schema.cache_clear()
        schema._validator.cache_clear()
        schema.schema_marker.cache_clear()
        with pytest.raises(RuntimeError, match="flow-plan-4.schema.json"):
            schema._schema()
    finally:
        schema._schema.cache_clear()
        schema._validator.cache_clear()
        schema.schema_marker.cache_clear()


def test_policy_and_param_forms_come_from_the_published_schema() -> None:
    form = schema.policy_form()
    assert [field["name"] for field in form] == [
        "retries",
        "retry_delay_seconds",
        "timeout",
        "save_payloads",
    ]
    by_name = {field["name"]: field for field in form}
    assert by_name["retries"]["type"] == "integer"
    assert by_name["retries"]["minimum"] == 0
    assert by_name["timeout"]["nullable"] is True
    assert by_name["timeout"]["exclusiveMinimum"] == 0
    assert by_name["save_payloads"]["type"] == "boolean"
    assert by_name["save_payloads"]["nullable"] is False

    param_names = [field["name"] for field in schema.param_form()]
    assert {"name", "type", "required", "default", "value", "read_only", "reason"} <= set(
        param_names
    )
    assert schema.schema_marker() == "flow-plan/4"


def test_removed_structural_fields_are_rejected(sample_plan) -> None:
    for field in ("frontier", "supplied", "propagated"):
        document = copy.deepcopy(sample_plan)
        if field == "frontier":
            document[field] = []
        else:
            document["nodes"][0]["policy"][field] = True
        message = _invalid(document)
        assert field in message or "additional" in message


def test_absent_optional_policy_field_stays_absent(sample_plan) -> None:
    document = copy.deepcopy(sample_plan)
    document["nodes"][0]["policy"].pop("save_payloads", None)

    result = WorkerResult(ok=True, plan=document)

    assert result.plan is not None
    assert "save_payloads" not in result.plan["nodes"][0]["policy"]
    validate_plan(result.plan)

    document["nodes"][0]["policy"]["save_payloads"] = True
    explicit = WorkerResult(ok=True, plan=document)
    assert explicit.plan is not None
    assert explicit.plan["nodes"][0]["policy"]["save_payloads"] is True
