"""flow-plan/3 validation refusals, document loading, and value decoding."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sequence_extensions.flow._internal.planning.document import PlanDocument


def _param(name="x"):
    return {"name": name, "type": "int", "required": False, "default": None}


def _policy():
    return {"retries": 0, "retry_delay_seconds": 0.0, "timeout": None}


def _node(node_id=0, name="leaf"):
    return {
        "id": node_id,
        "name": name,
        "kind": "node",
        "path": ["root", name],
        "instance": 1,
        "auto_resolve": False,
        "policy": _policy(),
        "params": [_param()],
    }


def _document(**overrides):
    doc = {"schema": "flow-plan/3", "parameters": [], "nodes": [], "edges": []}
    doc.update(overrides)
    return doc


def test_valid_document_with_node_and_edge_is_returned():
    doc = _document(
        parameters=[_param()],
        nodes=[_node(0), _node(1, "other")],
        edges=[{"from": 0, "to": 1, "param": "x"}],
    )
    assert PlanDocument.validate_plan_document(doc) is doc


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (lambda d: d.pop("edges"), "missing"),
        (lambda d: d.update(parameters={}), "parameters must be a list"),
        (lambda d: d.update(nodes={}), "nodes must be a list"),
        (lambda d: d.update(edges={}), "edges must be a list"),
        (lambda d: d.update(parameters=[123]), "parameters\\[0\\] must be an object"),
        (lambda d: d.update(parameters=[{**_param(), "extra": 1}]), "unknown setting"),
        (lambda d: d.update(parameters=[{"name": "x"}]), "missing"),
        (lambda d: d.update(parameters=[{**_param(), "name": ""}]), "non-empty string"),
        (lambda d: d.update(parameters=[{**_param(), "type": 1}]), "type must be a string"),
        (
            lambda d: d.update(parameters=[{**_param(), "required": 1}]),
            "required must be a boolean",
        ),
        (
            lambda d: d.update(parameters=[{**_param(), "read_only": "yes"}]),
            "read_only must be a boolean",
        ),
        (
            lambda d: d.update(parameters=[{**_param(), "reason": 1}]),
            "reason must be a string",
        ),
        (lambda d: d.update(nodes=[{**_node(), "extra": 1}]), "unknown setting"),
        (lambda d: d.update(nodes=[_strip_node()]), "missing"),
        (lambda d: d.update(nodes=[{**_node(), "id": True}]), "id must be a non-negative"),
        (lambda d: d.update(nodes=[{**_node(), "id": -1}]), "id must be a non-negative"),
        (lambda d: d.update(nodes=[_node(0), _node(0, "dup")]), "duplicate node id"),
        (lambda d: d.update(nodes=[{**_node(), "name": ""}]), "name must be a non-empty"),
        (lambda d: d.update(nodes=[{**_node(), "kind": "task"}]), "kind must be"),
        (lambda d: d.update(nodes=[{**_node(), "path": "root"}]), "path must be a list"),
        (lambda d: d.update(nodes=[{**_node(), "path": [1]}]), "list of strings"),
        (lambda d: d.update(nodes=[{**_node(), "instance": 0}]), "instance must be a positive"),
        (lambda d: d.update(nodes=[{**_node(), "instance": True}]), "instance must be a positive"),
        (lambda d: d.update(nodes=[{**_node(), "auto_resolve": 1}]), "auto_resolve"),
        (lambda d: d.update(nodes=[{**_node(), "policy": {"retries": 0}}]), "missing"),
        (
            lambda d: d.update(
                nodes=[
                    {
                        **_node(),
                        "policy": {"retries": -1, "retry_delay_seconds": 0, "timeout": None},
                    }
                ]
            ),
            "retries must be a non-negative integer",
        ),
        (
            lambda d: d.update(
                nodes=[
                    {
                        **_node(),
                        "policy": {"retries": 0, "retry_delay_seconds": -1, "timeout": None},
                    }
                ]
            ),
            "retry_delay_seconds must be >= 0",
        ),
        (
            lambda d: d.update(
                nodes=[
                    {
                        **_node(),
                        "policy": {"retries": 0, "retry_delay_seconds": "x", "timeout": None},
                    }
                ]
            ),
            "retry_delay_seconds must be a number",
        ),
        (
            lambda d: d.update(
                nodes=[
                    {
                        **_node(),
                        "policy": {
                            "retries": 0,
                            "retry_delay_seconds": float("nan"),
                            "timeout": None,
                        },
                    }
                ]
            ),
            "must be finite",
        ),
        (
            lambda d: d.update(
                nodes=[
                    {**_node(), "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": 0}}
                ]
            ),
            "timeout must be > 0",
        ),
        (
            lambda d: d.update(
                nodes=[
                    {
                        **_node(),
                        "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": "long"},
                    }
                ]
            ),
            "timeout must be a number",
        ),
        (
            lambda d: d.update(
                nodes=[
                    {
                        **_node(),
                        "policy": {
                            "retries": 0,
                            "retry_delay_seconds": 0.0,
                            "timeout": None,
                            "save_payloads": "yes",
                        },
                    }
                ]
            ),
            "save_payloads must be a boolean",
        ),
        (lambda d: d.update(nodes=[{**_node(), "params": {}}]), "params must be a list"),
        (lambda d: d.update(nodes=[{**_node(), "params": [{"name": "x"}]}]), "missing"),
        (lambda d: d.update(edges=[123]), "edges\\[0\\] must be an object"),
        (lambda d: d.update(edges=[{"from": 0}]), "missing"),
        (
            lambda d: d.update(nodes=[_node()], edges=[{"from": True, "to": 0}]),
            "from must be an integer",
        ),
        (lambda d: d.update(nodes=[_node()], edges=[{"from": 0, "to": 9}]), "unknown node id"),
        (
            lambda d: d.update(nodes=[_node()], edges=[{"from": 0, "to": 0, "param": 3}]),
            "param must be a string or null",
        ),
    ],
)
def test_invalid_documents_are_rejected(mutate, match):
    doc = _document(parameters=[_param()], nodes=[_node()])
    mutate(doc)
    with pytest.raises(ValueError, match=match):
        PlanDocument.validate_plan_document(doc)


def _strip_node():
    node = _node()
    node.pop("policy")
    return node


def test_non_dict_document_is_rejected():
    with pytest.raises(ValueError, match="document must be an object"):
        PlanDocument.validate_plan_document([])


def test_load_plan_document_dict_path_and_errors(tmp_path):
    doc = _document()
    assert PlanDocument.load_plan_document(doc) is doc

    path = tmp_path / "plan.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert PlanDocument.load_plan_document(path) == doc

    with pytest.raises(ValueError, match="cannot read plan document"):
        PlanDocument.load_plan_document(tmp_path / "missing.json")

    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        PlanDocument.load_plan_document(bad)

    array = tmp_path / "array.json"
    array.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        PlanDocument.load_plan_document(array)

    with pytest.raises(TypeError, match="plan must be"):
        PlanDocument.load_plan_document(123)


def test_decode_value_and_plan_decode_path_objects():
    encoded = {"path": "data/case.csv", "sha256": "abc"}
    assert PlanDocument.decode_value(encoded, "Path") == Path("data/case.csv")
    assert PlanDocument.decode_value(encoded, "") == Path("data/case.csv")
    assert PlanDocument.decode_value(encoded, "int") == encoded
    assert PlanDocument.decode_value({"path": "x"}, "Path") == {"path": "x"}

    doc = _document(
        parameters=[{**_param("file"), "type": "Path", "default": encoded, "value": encoded}],
        nodes=[_node()],
    )
    doc["nodes"][0]["params"] = [
        {**_param("file"), "type": "Path", "default": encoded, "value": encoded}
    ]
    decoded = PlanDocument.decode_plan(doc)
    assert decoded["parameters"][0]["default"] == Path("data/case.csv")
    assert decoded["parameters"][0]["value"] == Path("data/case.csv")
    assert decoded["nodes"][0]["params"][0]["default"] == Path("data/case.csv")
    assert decoded["nodes"][0]["params"][0]["value"] == Path("data/case.csv")
    assert doc["parameters"][0]["value"] == encoded  # deep copy, original untouched
