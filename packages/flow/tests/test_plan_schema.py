"""Published flow-plan/3 schema and validation."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from sequence_extensions.flow import FlowExecutor, gather, node
from sequence_extensions.flow._internal.planning.schema import plan_schema

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1] / "src/sequence_extensions/schemas/flow-plan-3.schema.json"
)


def _schema():
    return plan_schema()


def test_checked_in_schema_matches_plan_schema():
    assert json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) == _schema()
    assert SCHEMA_PATH.read_text(encoding="utf-8") == json.dumps(_schema(), indent=2) + "\n"


def test_old_schema_file_is_gone():
    old = SCHEMA_PATH.with_name("flow-plan-2.schema.json")
    assert not old.exists()


def test_schema_names_flow_plan_3_and_validates_export_plan(tmp_path):
    @node
    def leaf(x, scale=1):
        return x * scale

    @node
    def flow():
        return gather([leaf.submit(2), leaf.submit(3)])

    with FlowExecutor(log=None) as flow_exec:
        graph = flow_exec.construct(flow)
        doc = flow_exec.export_plan(graph, values=True)
    assert doc["schema"] == "flow-plan/3"
    jsonschema.validate(doc, _schema())


def test_construct_rejects_unknown_edge_target(tmp_path):
    @node
    def leaf(x):
        return x

    @node
    def flow(x=1):
        return leaf.submit(x)

    with FlowExecutor(log=None) as flow_exec:
        doc = flow_exec.export_plan(flow_exec.construct(flow), values=True)
    doc["edges"].append({"from": 0, "to": 99})
    with pytest.raises(ValueError, match="unknown node id"):
        FlowExecutor(log=None).construct(flow, plan=doc)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update(schema="flow-plan/2"),
        lambda d: d.update(options={}),
        lambda d: d["nodes"][0].pop("auto_resolve"),
        lambda d: d["nodes"][0]["policy"].update(retries=-1),
        lambda d: d["nodes"][0]["policy"].update(save_payloads="yes"),
        lambda d: d["nodes"][0]["params"].append({"name": "x"}),
        lambda d: d["parameters"][0].pop("required"),
    ],
)
def test_schema_rejects_invalid_documents(tmp_path, mutate):
    @node
    def leaf(x):
        return x

    @node
    def flow(x=1):
        return leaf.submit(x)

    with FlowExecutor(log=None) as flow_exec:
        doc = flow_exec.export_plan(flow_exec.construct(flow), values=True)
    mutate(doc)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, _schema())
    with pytest.raises(ValueError):
        FlowExecutor(log=None).construct(flow, plan=doc)
