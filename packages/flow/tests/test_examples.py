"""Runnable example functions and the shared CLI are executed and checked."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from packages.flow.examples import (
    campaign,
    cancel,
    cli,
    gather_shapes,
    graph_members,
    inspection,
    overview,
    planning,
    policies,
    process_nodes,
    run_log,
    shared_pool,
)
from sequence_extensions.flow import RunLog


def test_overview_example(tmp_path):
    out = tmp_path / "overview"
    result = overview.overview(out, workers=1)
    assert result["schema"] == "flow-plan/3"
    assert result["auto_resolve"] is True
    assert result["epochs"] == 5
    assert result["transient_provisional"] is True
    assert result["status"] == "ok"
    assert result["run_end_status"] == "ok"
    assert result["result"][0]["cases"] == ["c0", "c1"]
    assert result["result"][0]["epochs"] == [5, 3]
    assert Path(result["plan_path"]).exists()
    plan = json.loads(Path(result["plan_path"]).read_text(encoding="utf-8"))
    assert plan["schema"] == "flow-plan/3"
    assert not any("value" in param for entry in plan["nodes"] for param in entry["params"])
    records = RunLog.records(result["log"])
    assert len(records) == result["record_count"]
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"


def test_inspection_frontier_example():
    result = inspection.inspect_frontier(workers=1)
    assert result["prepare_value"] == {"case": "c0"}
    assert result["prepare_provisional"] is True
    assert result["partial"] is True
    assert result["evaluate_blocked"] is True
    assert result["train_values"] == [None, None]
    blocked_names = [name for name, _ in result["blocked"]]
    assert "gather" in blocked_names and "evaluate" in blocked_names


def test_open_one_node_example():
    result = inspection.open_one_node(workers=1)
    assert result["train_one_value"] == {"case": "c0", "epochs": 3, "score": 3.0}
    assert result["train_one_provisional"] is True
    assert result["train_two_value"] is None
    assert result["evaluate_blocked"] is True


def test_auto_resolve_one_example():
    result = inspection.auto_resolve_one(workers=1)
    assert result["train_one_auto_resolve"] is True
    assert result["train_one_value"]["case"] == "c0"
    assert result["train_two_auto_resolve"] is False
    assert result["train_two_value"] is None


def test_re_inspect_override_reset_example():
    result = inspection.re_inspect_override_reset(workers=1)
    assert result["initial_trains"] == 2
    assert result["override_limit"] == 3
    assert result["override_trains"] == 3
    assert result["reset_limit"] == 2
    assert result["reset_trains"] == 2
    assert result["auto_resolve"] is True


def test_export_inspection_and_values_example():
    result = planning.export_inspection_and_values(workers=1)
    assert result["schema"] == "flow-plan/3"
    assert result["inspection_nodes"] == ["expand"]
    assert result["inspection_has_values"] is False
    assert result["values_has_values"] is True
    assert result["before_limit"] == 2
    assert result["after_limit"] == 3


def test_save_and_load_plan_example(tmp_path):
    out = tmp_path / "plan"
    result = planning.save_and_load_plan(out, workers=1)
    assert result["schema"] == "flow-plan/3"
    assert Path(result["plan_path"]).exists()
    assert result["auto_resolve_nodes"] == ["expand", "prepare", "prepare"]
    assert result["has_node_values"] is False
    assert result["loaded_status"] == "ok"
    assert result["loaded_result"][0]["count"] == 2
    records = RunLog.records(result["log"])
    assert len(records) == result["record_count"]
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"


def test_plan_validation_refusal_example():
    result = planning.plan_validation_refusal(workers=1)
    assert result["schema"] == "flow-plan/2"
    assert "flow-plan/3" in result["error"]


def test_read_only_param_refusal_example():
    result = planning.read_only_param_refusal(workers=1)
    assert "read-only" in result["error"]
    assert "explicitly" in result["error"]
    assert result["params"] == {"case": "c0"}


def test_graph_members_example(tmp_path):
    out = tmp_path / "graph"
    result = graph_members.graph_members(out, workers=1)
    graph = result["graph"]
    assert "prepare" in graph["nodes"] and "train" in graph["nodes"]
    assert graph["find_by_path"] == "expand"
    assert graph["find_by_instance"] == 2
    assert graph["partial_before_run"] is True
    assert graph["partial_after_run"] is False
    assert graph["blocked_after_run"] == []
    assert any(name == "evaluate" for name, _ in graph["blocked_before_run"])
    assert graph["record_kinds"] == ["run_start", "run_end"]
    node = result["node"]
    assert node["name"] == "prepare"
    assert node["path"] == ["campaign", "expand", "prepare"]
    assert node["instance"] == 1
    assert node["params"] == {"case": "c0"}
    assert node["policy"] == {
        "retries": 0,
        "retry_delay_seconds": 0.0,
        "timeout": None,
        "save_payloads": False,
    }
    assert node["auto_resolve"] is True
    assert node["value"] == {"case": "c0"}
    assert node["provisional"] is True
    assert node["result"] == {"case": "c0"}
    assert node["children"] == ["train"]
    records = RunLog.records(result["log"])
    assert len(records) == graph["record_count"]
    assert result["status"] == "ok"


def test_gather_shapes_example():
    result = gather_shapes.gather_shapes(workers=1)
    assert result["status"] == "ok"
    assert result["list"] == [1, 2]
    assert result["tuple"] == [1, 2] and result["tuple_type"] == "tuple"
    assert result["pair"] == [1, 2] and result["pair_type"] == "Pair"
    assert result["dict"] == {"left": 1, "right": 2}
    assert result["set"] == [1, 3] and result["set_type"] == "set"
    assert result["frozenset"] == [2, 3]
    assert result["frozenset_type"] == "frozenset"
    assert result["bare"] == [1]
    assert result["iterable"] == [1, 2]


def test_retry_example(tmp_path):
    result = policies.retry_example(tmp_path / "retry", workers=1)
    assert result["result"] == 3
    assert result["statuses"] == ["error", "error", "ok"]
    assert result["policy"]["retries"] == 2
    assert result["policy"]["source"]["retries"] == "node"
    records = RunLog.filter(result["log"], record="node", node="flaky")
    assert [record["status"] for record in records] == ["error", "error", "ok"]


def test_policy_override_example(tmp_path):
    result = policies.policy_override_example(tmp_path / "override", workers=1)
    assert result["result"] == 2
    assert result["statuses"] == ["error", "ok"]
    assert result["policy"]["retries"] == 1
    assert result["policy"]["source"]["retries"] == "code"
    records = RunLog.filter(result["log"], record="node", node="defaulted")
    assert [record["status"] for record in records] == ["error", "ok"]


def test_timeout_example(tmp_path):
    result = policies.timeout_example(tmp_path / "timeout", workers=1)
    assert result["error"] == "TimeoutError"
    assert result["node"] == "too_slow"
    assert result["statuses"] == ["timeout"]
    records = RunLog.records(result["log"])
    assert records[-1]["record"] == "run_end"


def test_failure_example(tmp_path):
    result = policies.failure_example(tmp_path / "failure", workers=1)
    assert result["error"] == "deliberate failure"
    assert result["run_status"] == "error"
    assert result["skip_reason"] == "dependency failed"
    assert ["failing_root", "explode"] in result["failed_nodes"]
    skipped = RunLog.filter(result["log"], record="node", status="skipped")
    assert skipped[0]["reason"] == "dependency failed"


def test_fixed_clock_logs_example(tmp_path):
    result = run_log.fixed_clock_logs(tmp_path / "fixed", workers=1)
    assert result["byte_identical"] is True
    assert result["records_equal"] is True
    assert result["run_id"] == "log_demo-fixed"
    assert result["status"] == "ok"
    assert result["record_count"] == 9
    first, second = (Path(path) for path in result["logs"])
    assert first.read_bytes() == second.read_bytes()


def test_read_run_log_example(tmp_path):
    result = run_log.read_run_log(tmp_path / "read", workers=1)
    assert result["first_record"] == "run_start"
    assert result["last_record"] == "run_end"
    assert result["record_count"] == 9
    assert result["ok_node_records"] == 7
    assert result["square_records"] == 6
    summary = result["summary"]
    assert summary["run_id"] == "log_demo-fixed"
    assert summary["status"] == "ok"
    assert {node["node"] for node in summary["nodes"]} == {"collect", "square"}
    assert Path(result["log"]).exists()


def test_summary_mode_log_example(tmp_path):
    result = run_log.summary_mode_log(tmp_path / "summary", workers=1)
    assert result["status"] == "ok"
    assert result["summary_args"] == {"type": "list", "len": 20}
    assert Path(result["log"]).exists()


def test_disabled_log_example():
    result = run_log.disabled_log(workers=1)
    assert result["log"] is None
    assert result["status"] == "ok"
    assert result["result"] == {"count": 2, "values": [0, 1]}


def test_process_workers_example(tmp_path):
    result = process_nodes.process_workers_example(tmp_path / "process", workers=2, size=200000)
    assert result["status"] == "ok"
    assert len(result["result"]) == 4
    assert len(set(result["result"])) == 1
    assert result["result"][0] > 0
    assert result["workers"]
    assert all(worker.startswith("proc-") for worker in result["workers"])
    assert result["burn_attempts"] == 4
    records = RunLog.records(result["log"])
    assert len(records) == result["record_count"]
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert len(RunLog.filter(records, record="node", node="burn")) == 4


def test_shared_pool_example(tmp_path):
    result = shared_pool.shared_pool_example(tmp_path / "pool", workers=1)
    assert result["statuses"] == ["ok", "ok"]
    assert result["results"][0] == result["results"][1]
    assert result["pool_workers"] == 1
    for log in result["logs"]:
        records = RunLog.records(log)
        assert records[-1]["record"] == "run_end"
        assert records[-1]["status"] == "ok"


def test_cancel_run_example(tmp_path):
    out = tmp_path / "cancel"
    result = cancel.cancel_run(out, workers=1)
    assert result["status"] == "cancelled"
    assert result["result"] is None
    assert result["run_end_status"] == "cancelled"
    assert result["skipped"] == ["cancelled", "cancelled"]
    nodes = dict(result["nodes"])
    assert nodes["gated"] == "cancelled"
    assert nodes["after"] == "skipped"
    assert nodes["pending"] == "skipped"
    records = RunLog.records(result["log"])
    assert len(records) == result["record_count"]
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "cancelled"


def test_run_campaign_example(tmp_path):
    out = tmp_path / "campaign"
    result = campaign.run_campaign(out, workers=3)
    assert result["status"] == "ok"
    assert result["result"] == {"cases": 4, "passed": 2, "mean_score": pytest.approx(0.78)}
    assert result["retried"] == 4
    assert result["attempt"] == 1
    summary = result["summary"]
    assert summary["status"] == "ok"
    assert {tuple(entry["path"]) for entry in summary["nodes"]} == {
        ("campaign",),
        ("campaign", "count_cases"),
        ("campaign", "simulate"),
        ("campaign", "evaluate"),
        ("campaign", "summarize"),
    }
    records = RunLog.records(result["log"])
    assert len(records) == result["record_count"]
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    by_case = {}
    for record in RunLog.filter(records, record="node", node="simulate"):
        by_case.setdefault(Path(record["args"][0]["path"]).name, []).append(record["status"])
    assert by_case == {
        "c1.csv": ["error", "ok"],
        "c2.csv": ["error", "ok"],
        "c3.csv": ["error", "ok"],
        "c4.csv": ["error", "ok"],
    }


def test_cli_dispatch_and_printing(tmp_path, capsys):
    out = tmp_path / "cli"
    result = cli.main(
        [
            "overview",
            "gather_shapes",
            "plan_validation_refusal",
            "--out",
            str(out),
            "--workers",
            "1",
        ]
    )
    assert list(result) == ["overview", "gather_shapes", "plan_validation_refusal"]
    assert result["overview"]["schema"] == "flow-plan/3"
    assert result["gather_shapes"]["list"] == [1, 2]
    assert "flow-plan/3" in result["plan_validation_refusal"]["error"]
    assert (out / "overview" / "inspection-plan.json").exists()
    printed = capsys.readouterr().out
    assert "== overview ==" in printed
    assert "== gather_shapes ==" in printed
    assert "== plan_validation_refusal ==" in printed
