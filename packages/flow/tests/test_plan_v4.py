"""DR-026 override/exploration documents and current-code synchronization."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path

import jsonschema
import pytest

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.flow._internal.planning.resolution import PlanError

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1] / "src/sequence_extensions/schemas/flow-plan-4.schema.json"
)
TOP_LEVEL_KEYS = {"schema", "root", "parameters", "overrides", "nodes", "edges", "returned"}


def _restore(flow, root, document, *, expand=False):
    return flow.construct(flow.lazy_root(root, plan=document), plan=document, expand=expand)


def _composed(flow, root, *args, composers=()):
    graph = flow.construct(flow.lazy_root(root, *args), expand=False)
    flow.resolve(graph, graph._root)
    for name in composers:
        flow.resolve(graph, graph.find(name))
    return graph


def _document(flow, root, *args, composers=()):
    document = flow.export_plan(_composed(flow, root, *args, composers=composers))
    document.pop("frontier", None)
    document["overrides"] = []
    for entry in document["nodes"]:
        for param in entry["params"]:
            param.pop("supplied", None)
            param.pop("propagated", None)
    return document


def _override(document, name, path, instance=1, **changes):
    entry = {"name": name, "path": path, "instance": instance, **changes}
    document["overrides"].append(entry)
    return entry


def _campaign():
    calls = []

    @node
    def leaf(value=1, scale=1):
        calls.append(("leaf", value, scale))
        return value * scale

    @node
    def branch(value):
        calls.append(("branch", value))
        return leaf(value)

    @node
    def root(value=2):
        calls.append(("root", value))
        return branch(value)

    return root, calls


def test_schema_and_forged_cache_strict_display_round_trip_has_zero_bodies():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    root, calls = _campaign()
    with FlowExecutor(log=None) as flow:
        document = _document(flow, root, composers=("branch",))
        document["nodes"][0]["policy"]["retries"] = 99
        param = document["nodes"][1]["params"][0]
        param["value"] = 999
        param["read_only"] = False
        param["reason"] = "forged cache"
        calls.clear()
        restored = _restore(flow, root, document)
        assert calls == []
        assert flow.export_plan(restored) == document
        assert set(document) == TOP_LEVEL_KEYS
        jsonschema.validate(document, schema)


@pytest.mark.parametrize("field", ["frontier", "supplied", "propagated"])
def test_removed_schema_fields_are_rejected(field):
    root, _calls = _campaign()
    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        if field == "frontier":
            document[field] = []
        else:
            document["root"]["policy"][field] = True
        with pytest.raises(ValueError, match="unknown setting"):
            _restore(flow, root, document)


def test_override_shape_duplicate_identity_and_unknown_fields_are_rejected():
    root, _calls = _campaign()
    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        _override(document, "root", ["root"], auto_resolve=True, bogus=True)
        with pytest.raises(ValueError, match="unknown setting"):
            _restore(flow, root, document)

        document = _document(flow, root)
        _override(document, "root", ["root"], auto_resolve=True)
        _override(document, "root", ["root"], policy={"retries": 2})
        with pytest.raises(ValueError, match="duplicate override identity"):
            _restore(flow, root, document)


def test_explicit_code_bound_override_fails_during_sync_before_target():
    calls = []

    @node
    def leaf(value):
        calls.append("leaf")
        return value

    @node
    def root():
        calls.append("root")
        return leaf(3)

    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        _override(
            document,
            "leaf",
            ["root", "leaf"],
            params=[{"name": "value", "value": 4}],
        )
        calls.clear()
        restored = _restore(flow, root, document)
        with pytest.raises(PlanError, match=r"leaf.*root.*leaf.*1"):
            flow.resolve(restored, restored.find("leaf"))
        assert calls == ["root"]


def test_forged_cached_value_and_editability_never_execute():
    @node
    def leaf(value=1):
        return value

    @node
    def root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        param = document["nodes"][0]["params"][0]
        param.update(value=999, read_only=True, reason="forged")
        restored = _restore(flow, root, document)
        assert flow.run(restored).result == 1


def test_exact_override_ignores_unrelated_equal_values():
    @node
    def leaf(scale=1):
        return scale

    @node
    def root():
        return gather([leaf(), leaf()])

    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        _override(
            document,
            "leaf",
            ["root", "leaf"],
            instance=2,
            params=[{"name": "scale", "value": 3}],
        )
        restored = _restore(flow, root, document)
        assert flow.run(restored).result == [1, 3]


def test_nested_default_propagation_uses_python_not_cached_values():
    root, _calls = _campaign()
    with FlowExecutor(log=None) as flow:
        document = _document(flow, root, composers=("branch",))
        document["parameters"][0]["value"] = 5
        _override(
            document,
            "leaf",
            ["root", "branch", "leaf"],
            params=[{"name": "scale", "value": 3}],
        )
        document["nodes"][1]["params"][0]["value"] = 999
        restored = _restore(flow, root, document)
        assert flow.run(restored).result == 15


def test_targeted_leaf_and_composite_replay_only_prerequisites_without_log(tmp_path):
    root, calls = _campaign()
    with FlowExecutor(log=tmp_path) as flow:
        document = _document(flow, root, composers=("branch",))
        calls.clear()
        restored = _restore(flow, root, document)
        snapshot = flow.resolve(restored, restored.find("branch"))
        assert calls == [("root", 2), ("branch", 2)]
        assert restored.find("branch") not in snapshot
        assert restored.find("leaf") not in snapshot
        assert list(tmp_path.glob("*.jsonl")) == []

        calls.clear()
        restored = _restore(flow, root, document)
        snapshot = flow.resolve(restored, restored.find("leaf"))
        assert calls == [("root", 2), ("branch", 2), ("leaf", 2, 1)]
        assert snapshot[restored.find("leaf")] == 2
        assert list(tmp_path.glob("*.jsonl")) == []


def test_automatic_expansion_uses_post_override_root_auto():
    root, calls = _campaign()
    with FlowExecutor(log=None) as flow:
        disabled = _document(flow, root)
        _override(disabled, "root", ["root"], auto_resolve=False)
        calls.clear()
        graph = _restore(flow, root, disabled, expand=True)
        assert len(graph.nodes) == 1 and calls == []

        enabled = _document(flow, root)
        _override(enabled, "root", ["root"], auto_resolve=True)
        calls.clear()
        graph = _restore(flow, root, enabled, expand=True)
        assert calls == [("root", 2)]
        assert [item.name for item in graph.nodes] == ["root", "branch"]


def test_stale_saved_returned_identity_has_full_diagnostic():
    root, _calls = _campaign()
    with FlowExecutor(log=None) as flow:
        document = _document(flow, root, composers=("branch",))

        @node(name="root")
        def changed(value=2):
            return gather([])

        restored = _restore(flow, changed, document)
        with pytest.raises(PlanError, match=r"branch.*root.*branch.*1"):
            flow.resolve(restored, restored.find("branch"))


def test_success_and_failure_export_actual_structure_with_complete_logs(tmp_path):
    @node
    def leaf(fail=False):
        if fail:
            raise ValueError("leaf failed")
        return 4

    @node
    def root(fail=False):
        return leaf(fail)

    with FlowExecutor(log=tmp_path) as flow:
        document = _document(flow, root)
        graph = _restore(flow, root, document)
        run = flow.run(graph)
        plan = flow.export_plan(graph)
        assert run.result == 4
        assert [entry["name"] for entry in plan["nodes"]] == ["leaf"]
        assert plan["returned"] == [{"from": 1, "to": 0}]
        assert [r["record"] for r in graph.records][0] == "run_start"
        assert graph.records[-1]["status"] == "ok"

        document["parameters"][0]["value"] = True
        graph = _restore(flow, root, document)
        with pytest.raises(ValueError, match="leaf failed") as excinfo:
            flow.run(graph)
        assert [entry["name"] for entry in excinfo.value.plan["nodes"]] == ["leaf"]
        assert excinfo.value.plan["returned"] == [{"from": 1, "to": 0}]
        records = RunLog.records(excinfo.value.run.log)
        assert {r.get("node") for r in records if r["record"] == "node"} == {"root", "leaf"}
        assert records[-1]["status"] == "error"


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is unavailable")
def test_numeric_values_survive_browser_clone():
    @node
    def root(one, negative, large):
        return [one, negative, large]

    values = (1.0, -0.0, 9007199254740993)
    with FlowExecutor(log=None) as flow:
        graph = flow.construct(flow.lazy_root(root, *values), expand=False)
        document = flow.export_plan(graph)
        clone = subprocess.run(
            [
                "node",
                "-e",
                "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>"
                "process.stdout.write(JSON.stringify(JSON.parse(s))))",
            ],
            input=json.dumps(document),
            text=True,
            capture_output=True,
            check=True,
        )
        cloned = json.loads(clone.stdout)
        restored = _restore(flow, root, cloned)
        assert flow.export_plan(restored) == cloned == document
        decoded = {spec.name: spec.value for spec in restored._root._specs}
        assert isinstance(decoded["one"], float)
        assert math.copysign(1.0, decoded["negative"]) == -1.0
        assert decoded["large"] == 9007199254740993


def test_root_reset_restores_original_inputs_and_removes_new_names():
    @node
    def root(value=2):
        return value

    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        restored = _restore(flow, root, document)
        flow.override(restored, None, params={"value": 5, "introduced": 9})
        assert {entry["name"] for entry in flow.export_plan(restored)["parameters"]} == {
            "value",
            "introduced",
        }
        flow.reset_overrides(restored, None)
        exported = flow.export_plan(restored)
        assert [(entry["name"], entry["value"]) for entry in exported["parameters"]] == [
            ("value", 2)
        ]
        assert flow.run(restored).result == 2


def test_runtime_identity_scalars_match_json_schema_without_body_calls():
    root, calls = _campaign()
    with FlowExecutor(log=None) as flow:
        document = _document(flow, root, composers=("branch",))
        mutations = [
            ("root", "id", True),
            ("root", "instance", True),
            ("root", "auto_resolve", "yes"),
            ("nodes", 0, "id", True),
            ("nodes", 0, "instance", True),
            ("nodes", 0, "auto_resolve", "yes"),
        ]
        for mutation in mutations:
            forged = json.loads(json.dumps(document))
            if mutation[0] == "root":
                _, key, value = mutation
                forged["root"][key] = value
            else:
                _, index, key, value = mutation
                forged["nodes"][index][key] = value
            calls.clear()
            with pytest.raises(ValueError):
                _restore(flow, root, forged)
            assert calls == []


def test_edge_and_returned_ids_reject_booleans_without_body_calls():
    @node
    def leaf():
        return 1

    @node
    def root():
        return gather([leaf(), leaf()])

    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        for key in ("from", "to"):
            forged = json.loads(json.dumps(document))
            forged["edges"][0][key] = True
            with pytest.raises(ValueError, match="integer"):
                _restore(flow, root, forged)
        for key in ("from", "to"):
            forged = json.loads(json.dumps(document))
            forged["returned"][0][key] = True
            with pytest.raises(ValueError, match="integer"):
                _restore(flow, root, forged)


def test_old_plan_marker_fails_before_any_body():
    root, calls = _campaign()
    with FlowExecutor(log=None) as flow:
        document = _document(flow, root)
        document["schema"] = "flow-plan/3"
        calls.clear()
        with pytest.raises(ValueError, match="unsupported plan schema 'flow-plan/3'"):
            _restore(flow, root, document, expand=True)
        assert calls == []
