"""Engine tests: plan documents (``flow-plan/3``) and plan-based execution."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

import seq_ext_gui.engine as engine_module
from seq_ext_gui.contracts import (
    DiscoverResult,
    ExecuteResult,
    PlanResult,
    ResolveResult,
    ResolveTarget,
    WorkerRequest,
    encode_value,
    to_engine_plan,
)
from seq_ext_gui.engine import _override_from_plan, discover, execute, plan, resolve

RELATIVE_FLOW = '''\
"""Flow that reads a sibling file through a relative path at run time."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import node


@node
def relative() -> str:
    return Path("data.txt").read_text(encoding="utf-8").strip()
'''


RESOLVE_FLOW = '''\
"""Flow with an auto_resolve expander that submits child nodes."""

from __future__ import annotations

from sequence_extensions.flow import node
from sequence_extensions.futures import unpack


@node(auto_resolve=True)
def child(case: str) -> dict:
    return {"case": case}


@node(auto_resolve=True)
def expand(limit: int) -> list:
    return unpack([child(f"c{i}") for i in range(limit)])


@node
def campaign(limit: int = 2) -> list:
    return expand(limit)
'''


def _resolve_setup(tmp_path: Path) -> tuple[Path, dict]:
    flow = tmp_path / "resolve_flow.py"
    flow.write_text(RESOLVE_FLOW, encoding="utf-8")
    planned = plan(WorkerRequest(mode="plan", flow_file=str(flow), flow_name="campaign"))
    assert planned.ok, planned.error
    assert planned.plan is not None
    return flow, to_engine_plan(planned.plan)


def _request(sample_project, **kwargs) -> WorkerRequest:
    values = {"mode": "plan", "flow_file": str(sample_project.flow), "flow_name": "root"}
    values.update(kwargs)
    return WorkerRequest(**values)


def test_plan_requires_a_flow_when_ambiguous(sample_project) -> None:
    result = plan(WorkerRequest(mode="plan", flow_file=str(sample_project.flow)))

    assert result.ok is False
    assert {"double", "root", "scale"} <= set(result.available_flows)
    assert "no flow selected" in (result.error or "")


def test_plan_emits_the_v3_document_shape(sample_project) -> None:
    result = plan(_request(sample_project))

    assert result.ok, result.error
    assert result.plan is not None
    document = to_engine_plan(result.plan)
    assert document["schema"] == "flow-plan/3"
    assert "root" not in document
    assert "options" not in document
    assert all("auto_resolve" in node for node in document["nodes"])
    assert {node["name"] for node in document["nodes"]} >= {"double", "scale", "gather"}
    assert all(node["path"][0] == "root" for node in document["nodes"] if node["name"] != "gather")
    assert {node["instance"] for node in document["nodes"] if node["name"] == "scale"} == {1, 2}
    assert document["edges"]


def test_plan_preserves_engine_read_only_fields_without_gui_annotations(sample_project) -> None:
    result = plan(_request(sample_project))

    assert result.ok, result.error
    assert isinstance(result, PlanResult)
    assert result.plan is not None
    scale = next(node for node in result.plan["nodes"] if node["name"] == "scale")
    factor = next(param for param in scale["params"] if param["name"] == "factor")
    assert factor.get("read_only") is not True
    assert "editable" not in factor
    assert "note" not in factor

    double = next(node for node in result.plan["nodes"] if node["name"] == "double")
    bound = next(param for param in double["params"] if param["name"] == "x")
    assert bound["read_only"] is True
    assert bound["reason"] == "the code passes this value explicitly"
    assert "editable" not in bound
    assert "note" not in bound

    # Instances are edited independently, so no name-fan-out warning remains.
    assert not any("every instance" in warning for warning in result.warnings)


def test_plan_imports_a_hand_written_document(sample_project) -> None:
    seed = {
        "schema": "flow-plan/3",
        "parameters": [{"name": "n", "type": "int", "required": False, "default": 2, "value": 3}],
        "nodes": [
            {
                "name": "scale",
                "path": ["root", "scale"],
                "instance": 1,
                "params": [{"name": "factor", "type": "int", "default": 1, "value": 10}],
                "policy": {"retries": 2, "timeout": 5.0},
            }
        ],
        "edges": [],
    }

    result = plan(_request(sample_project, plan=seed))

    assert result.ok, result.error
    assert result.plan is not None
    document = to_engine_plan(result.plan)
    parameters = {param["name"]: param["value"] for param in document["parameters"]}
    assert parameters["n"] == 3
    assert "options" not in document

    scale_instances = [node for node in result.plan["nodes"] if node["name"] == "scale"]
    assert len(scale_instances) == 3
    edited = next(node for node in scale_instances if node["instance"] == 1)
    assert edited["policy"]["retries"] == 2
    assert edited["policy"]["timeout"] == 5.0
    assert edited["policy"]["retry_delay_seconds"] == 0.0
    factor = next(param for param in edited["params"] if param["name"] == "factor")
    assert factor["value"] == 10
    # Read-only status comes from fresh code values, not the imported edit.
    assert factor.get("read_only") is not True

    # The edit targets one occurrence; its siblings keep the fresh defaults.
    for node in scale_instances:
        if node["instance"] == 1:
            continue
        assert node["policy"]["retries"] == 0
        assert node["policy"]["timeout"] is None
        other = next(param for param in node["params"] if param["name"] == "factor")
        assert other["value"] == 1


def test_plan_imports_save_payloads_for_one_occurrence(sample_project) -> None:
    seed = {
        "schema": "flow-plan/3",
        "nodes": [
            {
                "name": "scale",
                "path": ["root", "scale"],
                "instance": 1,
                "policy": {
                    "retries": 0,
                    "retry_delay_seconds": 0.0,
                    "timeout": None,
                    "save_payloads": True,
                },
            }
        ],
        "edges": [],
    }

    result = plan(_request(sample_project, plan=seed))

    assert result.ok, result.error
    assert result.plan is not None
    scale_instances = [node for node in result.plan["nodes"] if node["name"] == "scale"]
    edited = next(node for node in scale_instances if node["instance"] == 1)
    assert edited["policy"]["save_payloads"] is True
    for node in scale_instances:
        if node["instance"] != 1:
            assert node["policy"]["save_payloads"] is False


def test_override_targets_the_selected_identity_only(sample_project) -> None:
    fresh = plan(_request(sample_project))
    assert fresh.ok, fresh.error
    assert fresh.plan is not None
    document = to_engine_plan(fresh.plan)
    seed = copy.deepcopy(document)
    selected = next(
        node for node in seed["nodes"] if node["name"] == "scale" and node["instance"] == 1
    )
    factor = next(param for param in selected["params"] if param["name"] == "factor")
    factor["value"] = 10
    selected["policy"]["retries"] = 2

    override, warnings = _override_from_plan(seed, document)

    assert not warnings
    assert override["nodes"] == [
        {
            "name": "scale",
            "path": ["root", "scale"],
            "instance": 1,
            "params": [{"name": "factor", "value": 10}],
            "policy": {"retries": 2},
        }
    ]


def test_override_skips_unchanged_values(sample_project) -> None:
    fresh = plan(_request(sample_project))
    assert fresh.ok, fresh.error
    assert fresh.plan is not None
    document = to_engine_plan(fresh.plan)

    override, warnings = _override_from_plan(document, document)

    assert not warnings
    assert "nodes" not in override


def test_override_round_trips_auto_resolve(sample_project) -> None:
    fresh = plan(_request(sample_project))
    assert fresh.ok, fresh.error
    assert fresh.plan is not None
    document = to_engine_plan(fresh.plan)
    seed = copy.deepcopy(document)
    selected = next(
        node for node in seed["nodes"] if node["name"] == "scale" and node["instance"] == 1
    )
    assert selected["auto_resolve"] is False
    selected["auto_resolve"] = True

    override, warnings = _override_from_plan(seed, document)

    assert not warnings
    assert override["nodes"] == [
        {
            "name": "scale",
            "path": ["root", "scale"],
            "instance": 1,
            "auto_resolve": True,
        }
    ]
    replanned = plan(_request(sample_project, plan=seed))
    assert replanned.ok, replanned.error
    assert replanned.plan is not None
    edited = next(
        node
        for node in replanned.plan["nodes"]
        if node["name"] == "scale" and node["instance"] == 1
    )
    sibling = next(
        node
        for node in replanned.plan["nodes"]
        if node["name"] == "scale" and node["instance"] == 2
    )
    assert edited["auto_resolve"] is True
    assert sibling["auto_resolve"] is False


def test_stale_identity_is_warned_and_not_applied_name_wide(sample_project) -> None:
    seed = {
        "schema": "flow-plan/3",
        "nodes": [
            {
                "name": "scale",
                "path": ["root", "scale"],
                "instance": 99,
                "params": [{"name": "factor", "value": 10}],
                "policy": {"retries": 2},
            }
        ],
    }

    result = plan(_request(sample_project, plan=seed))

    assert result.ok, result.error
    assert any(
        "node scale #99 no longer exists in the re-planned flow" in warning
        for warning in result.warnings
    )
    assert any(
        "select and edit a current occurrence after automatic synchronization" in warning
        for warning in result.warnings
    )
    assert all("re-Plan" not in warning for warning in result.warnings)
    assert result.plan is not None
    for node in result.plan["nodes"]:
        if node["name"] != "scale":
            continue
        assert node["policy"]["retries"] == 0
        factor = next(param for param in node["params"] if param["name"] == "factor")
        assert factor["value"] == 1


def test_legacy_node_seed_is_skipped_with_a_warning(sample_project) -> None:
    seed = {
        "schema": "flow-plan/3",
        "parameters": [{"name": "n", "type": "int", "required": False, "default": 2, "value": 3}],
        "nodes": [
            {
                "name": "scale",
                "params": [{"name": "factor", "value": 10}],
                "policy": {"retries": 2},
            }
        ],
    }

    result = plan(_request(sample_project, plan=seed))

    assert result.ok, result.error
    assert any("node scale has no identity" in warning for warning in result.warnings)
    assert any(
        "select and edit a current occurrence after automatic synchronization" in warning
        for warning in result.warnings
    )
    assert all("re-Plan" not in warning for warning in result.warnings)
    assert result.plan is not None
    # Root parameters still apply.
    parameters = {param["name"]: param["value"] for param in result.plan["parameters"]}
    assert parameters["n"] == 3
    for node in result.plan["nodes"]:
        if node["name"] != "scale":
            continue
        assert node["policy"]["retries"] == 0
        factor = next(param for param in node["params"] if param["name"] == "factor")
        assert factor["value"] == 1


def test_plan_rejects_a_non_v3_seed(sample_project) -> None:
    result = plan(_request(sample_project, plan={"schema": "flow-plan/2"}))

    assert result.ok is False
    assert "flow-plan/3" in (result.error or "")


def test_plan_reports_missing_required_root_input(sample_project) -> None:
    result = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(sample_project.required),
            flow_name="needs_input",
        )
    )

    assert result.ok is False
    assert "missing required root parameter(s): cases_dir" in (result.error or "")


def test_plan_rejects_unknown_root_parameters(sample_project) -> None:
    seed = {
        "schema": "flow-plan/3",
        "parameters": [{"name": "bogus", "value": 1}],
    }

    result = plan(_request(sample_project, plan=seed))

    assert result.ok is False
    assert "unknown root parameter" in (result.error or "")


def test_encode_value_returns_json_safe_values_and_maps_unsupported_to_none(tmp_path: Path) -> None:
    present = tmp_path / "data.txt"
    present.write_text("hi", encoding="utf-8")

    encoded = encode_value(present)
    assert encoded == {
        "path": str(present),
        "sha256": hashlib.sha256(b"hi").hexdigest(),
    }
    assert encode_value(3) == 3
    assert encode_value(None) is None
    assert encode_value((1, 2)) == [1, 2]
    assert encode_value({"nested": [True]}) == {"nested": [True]}
    assert encode_value({1, 2}) is None
    assert encode_value({"bad": {1, 2}}) is None


def test_plan_round_trips_a_path_parameter(
    sample_project, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_flow_calls = []
    real_run_flow = engine_module.run_flow

    def spy_run_flow(*args, **kwargs):
        run_flow_calls.append(kwargs)
        return real_run_flow(*args, **kwargs)

    monkeypatch.setattr(engine_module, "run_flow", spy_run_flow)
    seed = {
        "schema": "flow-plan/3",
        "parameters": [
            {
                "name": "cases_dir",
                "type": "Path",
                "required": True,
                "value": {"path": "cases"},
            }
        ],
    }

    planned = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(sample_project.required),
            flow_name="needs_input",
            plan=seed,
        )
    )

    assert planned.ok, planned.error
    assert len(run_flow_calls) == 1
    assert run_flow_calls[0]["root_inputs"] == {"cases_dir": Path("cases")}
    assert "document" not in run_flow_calls[0]
    assert planned.plan is not None
    parameter = next(param for param in planned.plan["parameters"] if param["name"] == "cases_dir")
    assert parameter["value"]["path"] == "cases"
    assert parameter["value"]["sha256"] is None

    document = json.loads(json.dumps(to_engine_plan(planned.plan)))
    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.required),
            flow_name="needs_input",
            plan=document,
        )
    )
    assert result.ok, result.error
    assert result.run is not None
    assert result.run.result == "cases"


def test_resolve_expands_the_auto_resolve_frontier(tmp_path: Path) -> None:
    flow, document = _resolve_setup(tmp_path)

    result = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="campaign",
            plan=document,
        )
    )

    assert result.ok, result.error
    assert result.mode == "resolve"
    assert result.flow_name == "campaign"
    assert result.plan is not None
    plan_nodes = {(node["name"], node["instance"]) for node in to_engine_plan(result.plan)["nodes"]}
    assert plan_nodes == {("expand", 1), ("child", 1), ("child", 2)}
    resolved = {(node.name, node.instance): node for node in result.resolved}
    assert resolved[("child", 1)].path == ["campaign", "expand", "child"]
    assert resolved[("child", 1)].provisional is True
    assert resolved[("child", 1)].value == {"case": "c0"}
    assert resolved[("child", 2)].provisional is True
    assert resolved[("child", 2)].value == {"case": "c1"}
    assert list(tmp_path.rglob("*.jsonl")) == []
    assert not (tmp_path / "logs").exists()


def test_resolve_targets_one_node_occurrence(tmp_path: Path) -> None:
    flow, document = _resolve_setup(tmp_path)
    frontier = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="campaign",
            plan=document,
        )
    )
    assert frontier.ok, frontier.error
    assert frontier.plan is not None

    result = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="campaign",
            plan=frontier.plan,
            target=ResolveTarget(
                name="child",
                path=["campaign", "expand", "child"],
                instance=2,
            ),
        )
    )

    assert result.ok, result.error
    assert result.plan is not None
    plan_nodes = {(node["name"], node["instance"]) for node in to_engine_plan(result.plan)["nodes"]}
    assert plan_nodes == {("expand", 1), ("child", 1), ("child", 2)}
    resolved = {(node.name, node.instance): node for node in result.resolved}
    assert resolved[("child", 1)].provisional is False
    assert resolved[("child", 1)].value is None
    assert resolved[("child", 2)].provisional is True
    assert resolved[("child", 2)].value == {"case": "c1"}
    assert resolved[("expand", 1)].provisional is False
    assert list(tmp_path.rglob("*.jsonl")) == []


def test_resolve_requires_a_plan(tmp_path: Path) -> None:
    flow, _document = _resolve_setup(tmp_path)

    result = resolve(WorkerRequest(mode="resolve", flow_file=str(flow), flow_name="campaign"))

    assert result.ok is False
    assert result.error == "resolve requires a plan"


def test_resolve_rejects_an_unknown_target(tmp_path: Path) -> None:
    flow, document = _resolve_setup(tmp_path)

    result = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="campaign",
            plan=document,
            target=ResolveTarget(name="missing"),
        )
    )

    assert result.ok is False
    assert "unknown node 'missing'" in (result.error or "")


def test_to_engine_plan_returns_a_deep_copy() -> None:
    plan_dict = {
        "parameters": [{"name": "n", "value": 1}],
        "nodes": [
            {
                "name": "x",
                "path": [],
                "instance": 1,
                "auto_resolve": False,
                "params": [{"name": "p", "value": 1, "read_only": True, "reason": "bound"}],
            }
        ],
    }

    copied = to_engine_plan(plan_dict)

    assert copied == plan_dict
    assert copied is not plan_dict
    assert copied["parameters"] is not plan_dict["parameters"]
    assert copied["nodes"][0] is not plan_dict["nodes"][0]
    copied["nodes"][0]["params"][0]["value"] = 99
    assert plan_dict["nodes"][0]["params"][0]["value"] == 1


def test_resolve_target_requires_both_path_and_instance() -> None:
    assert ResolveTarget(name="scale").path is None
    assert ResolveTarget(name="scale", path=["root", "scale"], instance=1).instance == 1
    with pytest.raises(ValidationError):
        ResolveTarget(name="scale", path=["root", "scale"])
    with pytest.raises(ValidationError):
        ResolveTarget(name="scale", instance=1)
    with pytest.raises(ValidationError):
        ResolveTarget(name="scale", path=["root", "scale"], instance=0)
    with pytest.raises(ValidationError):
        ResolveTarget(name="scale", path=["root", "scale"], instance=True)
    with pytest.raises(ValidationError):
        ResolveTarget(name="scale", bogus=1)


def test_mode_specific_results_narrow_mode() -> None:
    assert PlanResult(ok=True).mode == "plan"
    assert DiscoverResult(ok=True).mode == "discover"
    assert ResolveResult(ok=True).mode == "resolve"
    assert ExecuteResult(ok=True).mode == "execute"
    with pytest.raises(ValidationError):
        PlanResult(ok=True, mode="execute")


def test_flow_file_cwd_resolves_relative_paths(tmp_path: Path) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "data.txt").write_text("hello\n", encoding="utf-8")
    flow = nested / "relative.py"
    flow.write_text(RELATIVE_FLOW, encoding="utf-8")

    planned = plan(WorkerRequest(mode="plan", flow_file=str(flow), flow_name="relative"))
    assert planned.ok, planned.error
    assert planned.plan is not None

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(flow),
            flow_name="relative",
            plan=to_engine_plan(planned.plan),
        )
    )

    assert result.ok, result.error
    assert result.run is not None
    assert result.run.result == "hello"


def test_execute_requires_a_plan(sample_project) -> None:
    result = execute(_request(sample_project, mode="execute"))

    assert result.ok is False
    assert result.error == "execute requires a plan"


def test_discover_lists_every_node_card(sample_project) -> None:
    result = discover(WorkerRequest(mode="discover", flow_file=str(sample_project.flow)))

    assert result.ok, result.error
    assert result.mode == "discover"
    cards = {card.name: card for card in result.nodes}
    assert set(cards) == {"double", "root", "scale"}

    assert cards["double"].summary == "Double one value."
    assert cards["double"].description == "This second line must not leak into the card summary."
    assert cards["double"].signature == "(x: int) -> int"
    assert cards["scale"].summary == ""
    assert cards["scale"].signature == "(value: int, factor: int = 1) -> int"
    assert cards["root"].signature == "(n: int = 2, factor: int = 3) -> list"


def test_discover_reports_root_parameter_specs(sample_project) -> None:
    result = discover(WorkerRequest(mode="discover", flow_file=str(sample_project.flow)))

    assert result.ok, result.error
    cards = {card.name: card for card in result.nodes}
    root = [(p.name, p.type, p.required, p.default) for p in cards["root"].params]
    assert root == [("n", "int", False, 2), ("factor", "int", False, 3)]
    scale = [(p.name, p.type, p.required, p.default) for p in cards["scale"].params]
    assert scale == [("value", "int", True, None), ("factor", "int", False, 1)]
    assert all(p.default_note is None for p in cards["root"].params)


def test_discover_reports_a_required_path_parameter(sample_project) -> None:
    result = discover(
        WorkerRequest(
            mode="discover",
            flow_file=str(sample_project.required),
        )
    )

    assert result.ok, result.error
    (card,) = result.nodes
    assert card.name == "needs_input"
    assert card.signature == "(cases_dir: Path) -> str"
    (param,) = card.params
    assert param.name == "cases_dir"
    assert param.type == "Path"
    assert param.required is True
    assert param.default is None
    assert param.default_note is None


def test_discover_rejects_a_non_python_file(sample_project) -> None:
    notes = sample_project.root / "notes.txt"
    notes.write_text("not a flow\n", encoding="utf-8")

    result = discover(WorkerRequest(mode="discover", flow_file=str(notes)))

    assert result.ok is False
    assert result.mode == "discover"
    assert ".py" in (result.error or "")


def test_execute_round_trips_the_plan(sample_project, sample_plan) -> None:
    document = json.loads(json.dumps(sample_plan))
    log_dir = sample_project.root / "logs"

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.flow),
            flow_name="root",
            plan=document,
            log_dir=str(log_dir),
        )
    )

    assert result.ok, result.error
    assert result.run is not None
    assert result.run.status == "ok"
    # double(i) for i in range(3) is [0, 2, 4]; the imported plan sets factor=10.
    assert result.run.result == [0, 20, 40]
    assert result.run.log is not None
    assert Path(result.run.log).parent == log_dir
    assert list(log_dir.glob("*.jsonl"))
    assert result.plan is not None
    scale = next(node for node in result.plan["nodes"] if node["name"] == "scale")
    assert scale["policy"]["retries"] == 2


def test_execute_maps_flow_failure_to_result(sample_project, tmp_path: Path) -> None:
    planned = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(sample_project.failing),
            flow_name="failing",
        )
    )
    assert planned.ok, planned.error
    assert planned.plan is not None

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.failing),
            flow_name="failing",
            plan=to_engine_plan(planned.plan),
            log_dir=str(tmp_path / "logs"),
        )
    )

    assert result.ok is False
    assert result.run is not None
    assert result.run.status == "error"
    assert "kaboom" in (result.error or "")
    assert "kaboom" in (result.run.error or "")
    assert result.run.failed_nodes == [["failing", "boom"]]
    assert result.traceback
