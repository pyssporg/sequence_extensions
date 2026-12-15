"""Runnable examples are executed and checked through each main()."""

from __future__ import annotations

from pathlib import Path

import pytest

from packages.flow.examples import campaign as campaign_example
from packages.flow.examples import cancel, policies, process_nodes, run_log
from packages.flow.examples.plan_workflow import plan_workflow as plan_workflow_example
from sequence_extensions.flow import RunLog


def test_campaign_example_runs_and_logs(tmp_path, capsys):
    out = tmp_path / "campaign"
    result = campaign_example.main(["--out", str(out), "--workers", "3"])
    run = result["run"]
    assert run.status == "ok"
    assert run.result["cases"] == 4
    assert run.result["passed"] == 2
    assert run.result["mean_score"] == pytest.approx(0.78)
    assert result["retried"] == 4
    assert run.log.exists()
    summary = result["summary"]
    assert summary["status"] == "ok"
    assert {tuple(entry["path"]) for entry in summary["nodes"]} == {
        ("campaign",),
        ("campaign", "count_cases"),
        ("campaign", "simulate"),
        ("campaign", "evaluate"),
        ("campaign", "summarize"),
    }
    records = RunLog.records(run.log)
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
    assert "retried: 4 simulate attempts" in capsys.readouterr().out


def test_policies_example(tmp_path, capsys):
    result = policies.main(["--out", str(tmp_path)])
    assert result["retry"]["result"] == 3
    assert result["retry"]["statuses"] == ["error", "error", "ok"]
    assert result["defaults"]["result"] == 2
    assert result["defaults"]["statuses"] == ["error", "ok"]
    assert result["timeout"]["error"] == "TimeoutError"
    assert result["timeout"]["statuses"] == ["timeout"]
    assert result["failure"]["error"] == "deliberate failure"
    assert result["failure"]["run_status"] == "error"
    assert result["failure"]["skip_reason"] == "dependency failed"
    out = capsys.readouterr().out
    assert "retries:     ['error', 'error', 'ok']" in out


def test_run_log_example(tmp_path, capsys):
    result = run_log.main(["--out", str(tmp_path)])
    assert result["identical"] is True
    assert result["records_equal"] is True
    assert result["records"][0]["record"] == "run_start"
    assert result["records"][-1]["record"] == "run_end"
    assert len(result["squares"]) == 6
    assert result["summary"]["run_id"] == "log_demo-fixed"
    assert result["summary"]["status"] == "ok"
    assert result["summary_args"] == {"type": "list", "len": 20}
    assert result["quiet_log"] is None
    assert "fixed logs byte-identical: True" in capsys.readouterr().out


def test_plan_workflow_example(tmp_path, capsys):
    out = tmp_path / "plan_workflow"
    result = plan_workflow_example.main(["--out", str(out)])
    run = result["run"]
    assert run.status == "ok"
    # first score overridden scale 2.0: 4 + 4 + 6 = 14
    assert run.result == {"count": 3, "total": 14.0}
    assert run.log.exists()
    doc = result["document"]
    assert doc["schema"] == "flow-plan/3"
    assert "options" not in doc
    assert [entry["name"] for entry in doc["nodes"]] == [
        "score",
        "score",
        "score",
        "gather",
        "total",
    ]
    assert (out / "plan.json").exists()
    assert (out / "plan.override.json").exists()
    assert not (out / "plan.inspection.json").exists()
    assert result["loaded_run"].status == "ok"
    assert result["loaded_run"].result == {"count": 3, "total": 12.0}
    records = RunLog.records(run.log)
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "ok"
    out_text = capsys.readouterr().out
    assert "status:  ok" in out_text


def test_process_nodes_example(tmp_path, capsys):
    result = process_nodes.main(["--out", str(tmp_path), "--size", "200000"])
    assert result["run"].status == "ok"
    assert len(result["result"]) == 4
    assert len(set(result["result"])) == 1
    assert result["result"][0] > 0
    assert result["workers"]
    assert all(worker.startswith("proc-") for worker in result["workers"])
    records = RunLog.records(result["log"])
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert len(RunLog.filter(records, record="node", node="burn")) == 4
    assert "workers: ['proc-" in capsys.readouterr().out


def test_cancel_example(tmp_path, capsys):
    result = cancel.main(["--out", str(tmp_path)])
    run = result["run"]
    assert run.status == "cancelled"
    assert run.result is None
    assert run.error is None
    records = RunLog.records(run.log)
    assert records == result["records"]
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "cancelled"
    node_records = RunLog.filter(records, record="node")
    assert node_records == result["nodes"]
    by_node = {record["node"]: record for record in node_records}
    assert by_node["gated"]["status"] == "cancelled"
    assert by_node["after"]["status"] == "skipped"
    assert by_node["after"]["reason"] == "cancelled"
    assert by_node["pending"]["status"] == "skipped"
    assert by_node["pending"]["reason"] == "cancelled"
    out = capsys.readouterr().out
    assert "status:  cancelled" in out
