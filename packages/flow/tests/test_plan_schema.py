"""Published current flow-plan/4 schema and current-only validation."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, gather, node

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1] / "src/sequence_extensions/schemas/flow-plan-4.schema.json"
)


def _schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _document(flow_exec, flow):
    return flow_exec.export_plan(construct_node(flow_exec, flow))


def test_checked_in_current_schema_is_valid_and_old_artifact_is_gone():
    jsonschema.Draft202012Validator.check_schema(_schema())
    assert not SCHEMA_PATH.with_name("flow-plan-3.schema.json").exists()
    assert not SCHEMA_PATH.with_name("flow-plan-2.schema.json").exists()


def test_current_schema_validates_export_and_old_markers_fail_before_bodies():
    calls = []

    @node
    def leaf(x, scale=1):
        calls.append("leaf")
        return x * scale

    @node
    def flow():
        return gather([leaf(2), leaf(3)])

    with FlowExecutor(log=None) as flow_exec:
        doc = _document(flow_exec, flow)
    assert doc["schema"] == "flow-plan/4"
    jsonschema.validate(doc, _schema())

    calls.clear()
    with (
        FlowExecutor(log=None) as flow_exec,
        pytest.raises(ValueError, match="unsupported plan schema 'flow-plan/3'"),
    ):
        flow_exec.construct(flow_exec.lazy_root(flow, plan={**doc, "schema": "flow-plan/3"}))
    assert calls == []


def test_construct_rejects_unknown_edge_target():
    @node
    def leaf(x):
        return x

    @node
    def flow(x=1):
        return leaf(x)

    with FlowExecutor(log=None) as flow_exec:
        doc = _document(flow_exec, flow)
    doc["edges"].append({"from": 0, "to": 99, "param": None})
    with pytest.raises(ValueError, match="unknown node id"):
        construct_node(FlowExecutor(log=None), flow, plan=doc)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update(options={}),
        lambda d: d["nodes"][0].pop("auto_resolve"),
        lambda d: d["nodes"][0]["policy"].update(retries=-1),
        lambda d: d["nodes"][0]["policy"].update(save_payloads="yes"),
        lambda d: d["nodes"][0]["params"].append({"name": "x"}),
        lambda d: d["parameters"][0].pop("required"),
    ],
)
def test_schema_rejects_invalid_documents(mutate):
    @node
    def leaf(x):
        return x

    @node
    def flow(x=1):
        return leaf(x)

    with FlowExecutor(log=None) as flow_exec:
        doc = _document(flow_exec, flow)
    mutate(doc)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, _schema())
    with pytest.raises(ValueError):
        construct_node(FlowExecutor(log=None), flow, plan=doc)
