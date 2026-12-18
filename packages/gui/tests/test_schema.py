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
    assert "flow-plan/3" in message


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
    monkeypatch.setattr(schema, "_read_artifact", lambda: None)

    try:
        schema._schema.cache_clear()
        schema._validator.cache_clear()
        schema.schema_marker.cache_clear()
        with pytest.raises(RuntimeError, match="flow-plan-3.schema.json"):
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

    assert schema.policy_defaults() == {
        "retries": 0,
        "retry_delay_seconds": 0.0,
        "timeout": None,
        "save_payloads": False,
    }
    param_names = [field["name"] for field in schema.param_form()]
    assert {"name", "type", "required", "default", "value", "read_only", "reason"} <= set(
        param_names
    )
    assert schema.schema_marker() == "flow-plan/3"


def test_partial_seed_is_not_treated_as_a_complete_plan(
    sample_plan: dict[str, Any],
) -> None:
    assert schema.has_required_keys(sample_plan)
    partial = copy.deepcopy(sample_plan)
    partial["nodes"] = [{"name": "scale", "path": ["root", "scale"], "instance": 1}]
    assert not schema.has_required_keys(partial)


def test_absent_optional_policy_field_normalises_to_a_boolean() -> None:
    document = {
        "schema": "flow-plan/3",
        "parameters": [],
        "nodes": [
            {
                "id": 0,
                "name": "scale",
                "kind": "node",
                "path": ["root", "scale"],
                "instance": 1,
                "auto_resolve": False,
                "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": None},
                "params": [],
            }
        ],
        "edges": [],
    }

    result = WorkerResult(ok=True, plan=document)

    assert result.plan is not None
    assert result.plan["nodes"][0]["policy"]["save_payloads"] is False
    validate_plan(result.plan)

    document["nodes"][0]["policy"]["save_payloads"] = True
    explicit = WorkerResult(ok=True, plan=document)
    assert explicit.plan is not None
    assert explicit.plan["nodes"][0]["policy"]["save_payloads"] is True
