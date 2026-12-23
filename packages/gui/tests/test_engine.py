"""GUI worker tests for direct structural v4 planning, restore, and execution."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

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
    to_engine_plan,
)
from seq_ext_gui.engine import discover, execute, plan, resolve
from sequence_extensions.flow import RunLog
from sequence_extensions.flow_runner.headless import load_flow_module

RELATIVE_FLOW = """\
from pathlib import Path
from sequence_extensions.flow import node

@node
def relative() -> str:
    return Path("data.txt").read_text(encoding="utf-8").strip()
"""

AUTO_ROOT_FLOW = """\
from sequence_extensions.flow import node
CALLS = []

@node
def leaf():
    CALLS.append("leaf")
    return 1

@node(auto_resolve=True)
def auto_root():
    CALLS.append("root")
    return leaf()
"""

CHOSEN_FLOW = """\
from sequence_extensions.flow import gather, node
CALLS = []

@node
def leaf(value):
    CALLS.append(value)
    return value * 2

@node
def campaign():
    CALLS.append("campaign")
    return gather([leaf(1), leaf(2)])
"""

BRANCH_FLOW = """\
from sequence_extensions.flow import node
CALLS = []

@node
def leaf(value=1, scale=1):
    CALLS.append(("leaf", value, scale))
    return value * scale

@node
def branch(value):
    CALLS.append(("branch", value))
    return leaf(value)

@node
def root(value=2):
    CALLS.append(("root", value))
    return branch(value)
"""

CASCADE_FLOW = """\
from sequence_extensions.flow import gather, node
CALLS = []

@node(auto_resolve=True)
def child(case: str) -> dict:
    CALLS.append(case)
    return {"case": case}

@node(auto_resolve=True)
def expand(limit: int) -> list:
    CALLS.append("expand")
    return gather([child(f"c{i}") for i in range(limit)])

@node(auto_resolve=True)
def campaign(limit: int = 2) -> list:
    CALLS.append("campaign")
    return expand(limit)
"""


def _request(sample_project, **kwargs) -> WorkerRequest:
    values = {"mode": "plan", "flow_file": str(sample_project.flow), "flow_name": "root"}
    values.update(kwargs)
    return WorkerRequest(**values)


def _root_only(sample_project, **kwargs):
    values = {"root_inputs": {"n": 2}, "expand_auto": False}
    values.update(kwargs)
    result = plan(_request(sample_project, **values))
    assert result.ok, result.error
    assert result.plan is not None
    assert result.plan["schema"] == "flow-plan/4"
    assert result.plan["nodes"] == []
    return to_engine_plan(result.plan)


def test_plan_requires_a_flow_when_ambiguous(sample_project) -> None:
    result = plan(WorkerRequest(mode="plan", flow_file=str(sample_project.flow)))

    assert result.ok is False
    assert {"double", "root", "scale"} <= set(result.available_flows)
    assert "no flow selected" in (result.error or "")


def test_fresh_root_only_has_zero_body_calls_or_artifacts(tmp_path: Path) -> None:
    flow = tmp_path / "auto.py"
    flow.write_text(AUTO_ROOT_FLOW, encoding="utf-8")

    result = plan(
        WorkerRequest(mode="plan", flow_file=str(flow), flow_name="auto_root", expand_auto=False)
    )

    assert result.ok, result.error
    assert result.plan["schema"] == "flow-plan/4"
    assert result.plan_synchronized is False
    assert result.plan["root"]["auto_resolve"] is True
    assert result.plan["nodes"] == []
    assert result.plan["returned"] == []
    assert not result.resolved
    assert not (tmp_path / "logs").exists()
    assert not list(tmp_path.rglob("*.jsonl"))


def test_strict_restore_export_uses_one_direct_run_and_zero_body_calls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    flow = tmp_path / "auto.py"
    flow.write_text(AUTO_ROOT_FLOW, encoding="utf-8")
    request = WorkerRequest(
        mode="plan", flow_file=str(flow), flow_name="auto_root", expand_auto=False
    )
    fresh = plan(request)
    assert fresh.ok, fresh.error
    document = to_engine_plan(fresh.plan)
    calls = []
    real_run_flow = engine_module.run_flow

    def spy(*args, **kwargs):
        calls.append(kwargs)
        return real_run_flow(*args, **kwargs)

    monkeypatch.setattr(engine_module, "run_flow", spy)
    restored = plan(
        WorkerRequest(mode="plan", flow_file=str(flow), plan=document, expand_auto=False)
    )

    assert restored.ok, restored.error
    assert restored.plan_synchronized is False
    assert restored.plan == document
    assert len(calls) == 1
    assert calls[0]["document"] == document
    assert calls[0]["root_inputs"] is None
    assert calls[0]["expand_auto"] is False


def test_loaded_auto_overrides_precede_expansion(tmp_path: Path) -> None:
    flow = tmp_path / "auto.py"
    flow.write_text(AUTO_ROOT_FLOW, encoding="utf-8")
    fresh = plan(
        WorkerRequest(mode="plan", flow_file=str(flow), flow_name="auto_root", expand_auto=False)
    )
    document = to_engine_plan(fresh.plan)

    document["overrides"] = [
        {
            "name": "auto_root",
            "path": ["auto_root"],
            "instance": 1,
            "auto_resolve": False,
        }
    ]
    closed = plan(WorkerRequest(mode="plan", flow_file=str(flow), plan=document))
    assert closed.ok, closed.error
    assert closed.plan["nodes"] == []
    assert closed.plan_synchronized is True
    assert closed.plan["root"]["auto_resolve"] is False

    document["overrides"] = [
        {
            "name": "auto_root",
            "path": ["auto_root"],
            "instance": 1,
            "auto_resolve": True,
        }
    ]
    opened = plan(WorkerRequest(mode="plan", flow_file=str(flow), plan=document))
    assert opened.ok, opened.error
    assert opened.plan["root"]["auto_resolve"] is True
    assert [entry["name"] for entry in opened.plan["nodes"]] == ["leaf"]


def test_v4_selects_document_root_and_rejects_explicit_mismatch(sample_project) -> None:
    document = _root_only(sample_project)
    selected = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(sample_project.flow),
            plan=document,
            expand_auto=False,
        )
    )
    assert selected.ok, selected.error
    assert selected.flow_name == "root"

    mismatch = plan(_request(sample_project, flow_name="scale", plan=document))
    assert mismatch.ok is False
    assert "does not match document root" in (mismatch.error or "")


def test_old_plan_markers_are_rejected_before_operations(
    sample_project, monkeypatch: pytest.MonkeyPatch
) -> None:
    document = _root_only(sample_project)
    calls = []

    def fail_if_called(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("old plan reached runner")

    monkeypatch.setattr(engine_module, "run_flow", fail_if_called)
    for marker in ("flow-plan/3", "flow-plan/2", "flow-plan/1"):
        old = to_engine_plan(document)
        old["schema"] = marker
        for operation in (plan, resolve, execute):
            result = operation(_request(sample_project, plan=old))
            assert result.ok is False
            assert f"unsupported plan document schema {marker!r}" in (result.error or "")
            assert "only flow-plan/4 is supported" in (result.error or "")
    assert calls == []


def test_root_inputs_support_reserved_plan_and_are_fresh_only(tmp_path: Path) -> None:
    flow = tmp_path / "reserved.py"
    flow.write_text(
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def root(plan, plain):\n"
        "    return {'plan': plan, 'plain': plain}\n",
        encoding="utf-8",
    )
    request = WorkerRequest(
        mode="plan",
        flow_file=str(flow),
        flow_name="root",
        root_inputs={"plan": 3, "plain": 4},
        expand_auto=False,
    )
    planned = plan(request)
    assert planned.ok, planned.error
    values = {entry["name"]: entry["value"] for entry in planned.plan["parameters"]}
    assert values == {"plan": 3, "plain": 4}

    executed = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(flow),
            flow_name="root",
            plan=planned.plan,
            log_dir=str(tmp_path / "logs"),
        )
    )
    assert executed.ok, executed.error
    assert executed.run.result == {"plan": 3, "plain": 4}

    rejected = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(flow),
            flow_name="root",
            plan=planned.plan,
            root_inputs={"plan": 9},
        )
    )
    assert rejected.ok is False
    assert "only without a plan document" in (rejected.error or "")


def test_path_root_input_round_trips_lossless_v4(sample_project) -> None:
    planned = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(sample_project.required),
            flow_name="needs_input",
            root_inputs={"cases_dir": "cases"},
            expand_auto=False,
        )
    )
    assert planned.ok, planned.error
    parameter = planned.plan["parameters"][0]
    assert parameter["value"] == {"$flow": "path", "value": "cases"}

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.required),
            flow_name="needs_input",
            plan=planned.plan,
        )
    )
    assert result.ok, result.error
    assert result.run.result == "cases"


def test_tagged_numbers_survive_direct_restore_without_reencoding(tmp_path: Path) -> None:
    flow = tmp_path / "numbers.py"
    flow.write_text(
        "from sequence_extensions.flow import node\n"
        "CALLS = []\n"
        "@node\n"
        "def numbers(whole: float, signed_zero: float, unsafe_int: int):\n"
        "    CALLS.append((whole, signed_zero, unsafe_int))\n"
        "    return whole, signed_zero, unsafe_int\n",
        encoding="utf-8",
    )
    fresh = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(flow),
            flow_name="numbers",
            root_inputs={
                "whole": 1.0,
                "signed_zero": -0.0,
                "unsafe_int": 9007199254740993,
            },
            expand_auto=False,
        )
    )
    assert fresh.ok, fresh.error
    document = to_engine_plan(fresh.plan)

    restored = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(flow),
            plan=document,
            expand_auto=False,
        )
    )

    assert restored.ok, restored.error
    assert restored.plan == document
    assert restored.plan is not document
    assert restored.plan["parameters"][0]["value"] == {"$flow": "float", "value": "1.0"}
    assert restored.plan["parameters"][1]["value"] == {"$flow": "float", "value": "-0.0"}
    assert restored.plan["parameters"][2]["value"] == {
        "$flow": "int",
        "value": "9007199254740993",
    }


def _explored_document(flow: Path, target_name="branch", **kwargs) -> dict:
    values = {"root_inputs": {"value": 4}, **kwargs}
    fresh = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(flow),
            flow_name="root",
            expand_auto=False,
            **values,
        )
    )
    assert fresh.ok, fresh.error
    document = to_engine_plan(fresh.plan)
    document["overrides"] = [
        {"name": "root", "path": ["root"], "instance": 1, "auto_resolve": True}
    ]
    composed = plan(WorkerRequest(mode="plan", flow_file=str(flow), plan=document))
    assert composed.ok, composed.error
    opened = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="root",
            plan=composed.plan,
            target=ResolveTarget(name=target_name, path=["root", target_name], instance=1),
        )
    )
    assert opened.ok, opened.error
    return to_engine_plan(opened.plan)


def test_strict_forged_cache_display_export_and_execution(tmp_path: Path) -> None:
    flow = tmp_path / "branch.py"
    flow.write_text(BRANCH_FLOW, encoding="utf-8")
    document = _explored_document(flow)
    leaf = next(entry for entry in document["nodes"] if entry["name"] == "leaf")
    leaf["policy"]["retries"] = 99
    leaf["params"][0].update(value=999, read_only=True, reason="forged cache")
    module = load_flow_module(flow)
    module.CALLS.clear()

    displayed = plan(
        WorkerRequest(mode="plan", flow_file=str(flow), plan=document, expand_auto=False)
    )

    assert displayed.ok, displayed.error
    assert displayed.plan_synchronized is False
    assert displayed.plan == document
    assert module.CALLS == []

    executed = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(flow),
            flow_name="root",
            plan=document,
            log_dir=str(tmp_path / "logs"),
        )
    )
    assert executed.ok, executed.error
    assert executed.plan_synchronized is True
    assert executed.run.result == 4


def test_explicit_code_bound_override_fails_safely_during_sync(tmp_path: Path) -> None:
    flow = tmp_path / "branch.py"
    flow.write_text(BRANCH_FLOW, encoding="utf-8")
    document = _explored_document(flow)
    document["overrides"].append(
        {
            "name": "leaf",
            "path": ["root", "branch", "leaf"],
            "instance": 1,
            "params": [{"name": "value", "value": 4}],
        }
    )

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(flow),
            flow_name="root",
            plan=document,
            log_dir=str(tmp_path / "logs"),
        )
    )

    assert result.ok is False
    assert "leaf" in (result.error or "")
    assert "read_only" in (result.error or "") or "code" in (result.error or "")
    assert "leaf" not in [call[0] for call in load_flow_module(flow).CALLS]


def test_exact_override_ignores_unrelated_equal_values(tmp_path: Path) -> None:
    flow = tmp_path / "equal.py"
    flow.write_text(
        "from sequence_extensions.flow import gather, node\n"
        "@node\n"
        "def leaf(scale=1):\n"
        "    return scale\n"
        "@node\n"
        "def root():\n"
        "    return gather([leaf(), leaf()])\n",
        encoding="utf-8",
    )
    document = _explored_document(flow, target_name="leaf", root_inputs={})
    document["overrides"].append(
        {
            "name": "leaf",
            "path": ["root", "leaf"],
            "instance": 2,
            "params": [{"name": "scale", "value": 3}],
        }
    )

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(flow),
            flow_name="root",
            plan=document,
            log_dir=str(tmp_path / "logs"),
        )
    )

    assert result.ok, result.error
    assert result.plan_synchronized is True
    assert result.run.result == [1, 3]


def test_nested_default_propagation_ignores_cached_values(tmp_path: Path) -> None:
    flow = tmp_path / "branch.py"
    flow.write_text(BRANCH_FLOW, encoding="utf-8")
    document = _explored_document(flow)
    document["parameters"][0]["value"] = 5
    document["overrides"].append(
        {
            "name": "leaf",
            "path": ["root", "branch", "leaf"],
            "instance": 1,
            "params": [{"name": "scale", "value": 3}],
        }
    )
    leaf = next(entry for entry in document["nodes"] if entry["name"] == "leaf")
    leaf["params"][0]["value"] = 999

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(flow),
            flow_name="root",
            plan=document,
            log_dir=str(tmp_path / "logs"),
        )
    )

    assert result.ok, result.error
    assert result.run.result == 15


def test_composite_resolve_pends_returned_work_before_leaf_resolve(tmp_path: Path) -> None:
    flow = tmp_path / "branch.py"
    flow.write_text(BRANCH_FLOW, encoding="utf-8")
    document = _explored_document(flow)
    module = load_flow_module(flow)
    module.CALLS.clear()

    composite = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="root",
            plan=document,
            target=ResolveTarget(name="branch", path=["root", "branch"], instance=1),
        )
    )

    assert composite.ok, composite.error
    assert composite.plan_synchronized is True
    snapshots = {entry.name: entry for entry in composite.resolved}
    assert snapshots["branch"].provisional is False
    assert snapshots["leaf"].provisional is False
    assert module.CALLS == [("root", 4), ("branch", 4)]

    module.CALLS.clear()
    leaf = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="root",
            plan=composite.plan,
            target=ResolveTarget(name="leaf", path=["root", "branch", "leaf"], instance=1),
        )
    )
    assert leaf.ok, leaf.error
    snapshots = {entry.name: entry for entry in leaf.resolved}
    assert snapshots["leaf"].provisional is True
    assert snapshots["leaf"].value == 4
    assert module.CALLS == [("root", 4), ("branch", 4), ("leaf", 4, 1)]
    assert not list(tmp_path.rglob("*.jsonl"))


def test_resolve_real_root_then_child_returns_pure_enlarged_v4(tmp_path: Path) -> None:
    flow = tmp_path / "chosen.py"
    flow.write_text(CHOSEN_FLOW, encoding="utf-8")
    fresh = plan(
        WorkerRequest(mode="plan", flow_file=str(flow), flow_name="campaign", expand_auto=False)
    )
    assert fresh.ok, fresh.error
    assert fresh.plan["nodes"] == []

    opened = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="campaign",
            plan=fresh.plan,
            target=ResolveTarget(name="campaign", path=["campaign"], instance=1),
        )
    )
    assert opened.ok, opened.error
    assert opened.plan_synchronized is True
    assert opened.plan["schema"] == "flow-plan/4"
    assert {entry["name"] for entry in opened.plan["nodes"]} == {"leaf", "gather"}
    assert {entry.name for entry in opened.resolved} == {"campaign", "leaf", "gather"}
    assert all(not entry.provisional for entry in opened.resolved)
    assert all(
        "provisional" not in entry and "resolved_value" not in entry
        for entry in opened.plan["nodes"]
    )
    assert not list(tmp_path.rglob("*.jsonl"))

    resolved = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            plan=opened.plan,
            target=ResolveTarget(name="leaf", path=["campaign", "leaf"], instance=2),
        )
    )
    assert resolved.ok, resolved.error
    snapshots = {(entry.name, entry.instance): entry for entry in resolved.resolved}
    assert snapshots[("leaf", 1)].provisional is False
    assert snapshots[("leaf", 2)].provisional is True
    assert snapshots[("leaf", 2)].value == 4
    assert not list(tmp_path.rglob("*.jsonl"))


def test_child_auto_cascade_requires_untargeted_expansion(tmp_path: Path) -> None:
    flow = tmp_path / "cascade.py"
    flow.write_text(CASCADE_FLOW, encoding="utf-8")
    fresh = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(flow),
            flow_name="campaign",
            root_inputs={"limit": 2},
            expand_auto=False,
        )
    )
    opened = resolve(
        WorkerRequest(
            mode="resolve",
            flow_file=str(flow),
            flow_name="campaign",
            plan=fresh.plan,
            target=ResolveTarget(name="campaign", path=["campaign"], instance=1),
        )
    )
    assert opened.ok, opened.error
    assert [entry["name"] for entry in opened.plan["nodes"]] == ["expand"]
    assert all(entry.name != "child" for entry in opened.resolved)

    cascaded = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(flow),
            flow_name="campaign",
            root_inputs={"limit": 2},
        )
    )
    assert cascaded.ok, cascaded.error
    assert {entry["name"] for entry in cascaded.plan["nodes"]} == {
        "expand",
        "child",
        "gather",
    }


def test_execute_restored_plan_recomposes_with_complete_log(
    sample_project, sample_plan, monkeypatch: pytest.MonkeyPatch
) -> None:
    log_dir = sample_project.root / "logs"

    def unexpected_resolve(*args, **kwargs):
        raise AssertionError("Execute performed preliminary Resolve")

    monkeypatch.setattr(engine_module, "resolve_flow", unexpected_resolve)
    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.flow),
            flow_name="root",
            plan=sample_plan,
            log_dir=str(log_dir),
        )
    )

    assert result.ok, result.error
    assert result.plan_synchronized is True
    assert result.run.status == "ok"
    assert result.run.result == [0, 20, 40]
    records = RunLog.records(result.run.log)
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert {record["node"] for record in records if record["record"] == "node"} >= {
        "root",
        "double",
        "scale",
    }


def test_execute_uses_post_execution_plan(sample_project) -> None:
    input_document = _root_only(sample_project)

    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.flow),
            flow_name="root",
            plan=input_document,
            log_dir=str(sample_project.root / "logs"),
        )
    )

    assert result.ok, result.error
    assert result.plan_synchronized is True
    assert result.run.result == [0, 2]
    assert result.plan["nodes"]
    assert result.plan["nodes"] != input_document["nodes"]
    assert {entry["name"] for entry in result.plan["nodes"]} >= {"double", "scale"}
    assert all("provisional" not in entry for entry in result.plan["nodes"])


def test_execute_maps_flow_failure_to_result(sample_project, tmp_path: Path) -> None:
    planned = plan(
        WorkerRequest(mode="plan", flow_file=str(sample_project.failing), flow_name="failing")
    )
    assert planned.ok, planned.error
    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.failing),
            flow_name="failing",
            plan=planned.plan,
            log_dir=str(tmp_path / "logs"),
        )
    )

    assert result.ok is False
    assert result.run.status == "error"
    assert "kaboom" in result.error
    assert result.run.failed_nodes == [["failing", "boom"]]
    assert result.traceback


def test_execute_error_prefers_exception_structural_plan(
    sample_project, monkeypatch: pytest.MonkeyPatch
) -> None:
    input_document = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(sample_project.failing),
            flow_name="failing",
            expand_auto=False,
        )
    )
    assert input_document.ok, input_document.error
    input_document = to_engine_plan(input_document.plan)
    input_document["overrides"] = [
        {
            "name": "failing",
            "path": ["failing"],
            "instance": 1,
            "auto_resolve": True,
        }
    ]
    partial = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(sample_project.failing),
            flow_name="failing",
            plan=input_document,
        )
    )
    assert partial.ok, partial.error
    partial = to_engine_plan(partial.plan)
    boom = next(entry for entry in partial["nodes"] if entry["name"] == "boom")

    failure = ValueError("kaboom")
    failure.plan = partial
    failure.run = SimpleNamespace(
        status="error",
        result=None,
        run_id="run-1",
        node="failing",
        duration_ms=1,
        attempt=1,
        started="start",
        ended="end",
        log=None,
        error=ValueError("kaboom"),
        failed_nodes=[["failing", "boom"]],
    )

    def raise_failure(*args, **kwargs):
        raise failure

    monkeypatch.setattr(engine_module, "run_flow", raise_failure)
    root_only = to_engine_plan(input_document)
    root_only["overrides"] = [
        {
            "name": "failing",
            "path": ["failing"],
            "instance": 1,
            "auto_resolve": False,
        }
    ]
    result = execute(
        WorkerRequest(
            mode="execute",
            flow_file=str(sample_project.failing),
            flow_name="failing",
            plan=root_only,
        )
    )

    assert result.ok is False
    assert result.error == "kaboom"
    assert result.plan_synchronized is True
    assert result.plan == partial
    assert result.plan["nodes"] != root_only["nodes"]
    assert {"from": boom["id"], "to": 0} in result.plan["returned"]
    assert all("provisional" not in entry for entry in result.plan["nodes"])
    assert result.run.status == "error"
    assert result.run.failed_nodes == [["failing", "boom"]]


def test_flow_file_cwd_resolves_relative_paths(tmp_path: Path) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "data.txt").write_text("hello\n", encoding="utf-8")
    flow = nested / "relative.py"
    flow.write_text(RELATIVE_FLOW, encoding="utf-8")
    planned = plan(WorkerRequest(mode="plan", flow_file=str(flow), flow_name="relative"))
    assert planned.ok, planned.error

    result = execute(
        WorkerRequest(mode="execute", flow_file=str(flow), flow_name="relative", plan=planned.plan)
    )
    assert result.ok, result.error
    assert result.run.result == "hello"


def test_execute_and_resolve_require_a_plan(sample_project) -> None:
    executed = execute(_request(sample_project, mode="execute"))
    assert executed.ok is False
    assert executed.error == "execute requires a plan"

    resolved = resolve(_request(sample_project, mode="resolve"))
    assert resolved.ok is False
    assert resolved.error == "resolve requires a plan"


def test_discover_lists_every_node_card(sample_project) -> None:
    result = discover(WorkerRequest(mode="discover", flow_file=str(sample_project.flow)))

    assert result.ok, result.error
    cards = {card.name: card for card in result.nodes}
    assert set(cards) == {"double", "root", "scale"}
    assert cards["double"].summary == "Double one value."
    assert cards["double"].description == "This second line must not leak into the card summary."
    assert cards["double"].signature == "(x: int) -> int"
    assert cards["root"].signature == "(n: int = 2, factor: int = 3) -> list"


def test_discover_reports_root_parameter_specs(sample_project) -> None:
    result = discover(WorkerRequest(mode="discover", flow_file=str(sample_project.flow)))
    cards = {card.name: card for card in result.nodes}
    assert [(p.name, p.type, p.required, p.default) for p in cards["root"].params] == [
        ("n", "int", False, 2),
        ("factor", "int", False, 3),
    ]


def test_discover_reports_a_required_path_parameter(sample_project) -> None:
    result = discover(WorkerRequest(mode="discover", flow_file=str(sample_project.required)))
    assert result.ok, result.error
    (card,) = result.nodes
    assert card.signature == "(cases_dir: Path) -> str"
    assert card.params[0].required is True
    assert card.params[0].default is None


def test_discover_preserves_unsafe_integer_as_read_only_form_text(tmp_path: Path) -> None:
    flow = tmp_path / "unsafe.py"
    flow.write_text(
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def unsafe(value: int = 9007199254740993):\n"
        "    return value\n",
        encoding="utf-8",
    )
    discovered = discover(WorkerRequest(mode="discover", flow_file=str(flow)))
    assert discovered.ok, discovered.error
    (param,) = discovered.nodes[0].params
    assert param.default == "9007199254740993"
    assert param.default_note == "unsafe integer"

    restored = plan(
        WorkerRequest(
            mode="plan",
            flow_file=str(flow),
            flow_name="unsafe",
            root_inputs={"value": param.default},
            expand_auto=False,
        )
    )
    assert restored.ok, restored.error
    assert restored.plan["parameters"][0]["value"] == {
        "$flow": "int",
        "value": "9007199254740993",
    }


def test_discover_rejects_a_non_python_file(sample_project) -> None:
    notes = sample_project.root / "notes.txt"
    notes.write_text("not a flow\n", encoding="utf-8")
    result = discover(WorkerRequest(mode="discover", flow_file=str(notes)))
    assert result.ok is False
    assert ".py" in result.error


def test_to_engine_plan_returns_a_deep_copy(sample_plan) -> None:
    copied = to_engine_plan(sample_plan)
    assert copied == sample_plan
    assert copied is not sample_plan
    assert copied["parameters"] is not sample_plan["parameters"]
    assert copied["nodes"] is not sample_plan["nodes"]
    copied["nodes"][0]["params"][0]["value"] = 99
    assert sample_plan["nodes"][0]["params"][0]["value"] != 99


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
        ResolveTarget(name="scale", instance=True)
    with pytest.raises(ValidationError):
        ResolveTarget(name="scale", bogus=1)


def test_mode_specific_results_narrow_mode() -> None:
    assert PlanResult(ok=True).mode == "plan"
    assert PlanResult(ok=True).plan_synchronized is False
    assert DiscoverResult(ok=True).mode == "discover"
    assert ResolveResult(ok=True).mode == "resolve"
    assert ExecuteResult(ok=True).mode == "execute"
    with pytest.raises(ValidationError):
        PlanResult(ok=True, mode="execute")
