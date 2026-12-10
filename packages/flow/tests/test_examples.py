"""The runnable flow examples are part of the test suite.

Every runnable flow example under ``packages/flow/examples/`` is executed here
and checked against the behaviour the usage documentation promises, through
each example's ``main()``.  If an example drifts from the library, these tests
fail before the documentation can rot.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from packages.flow.examples import campaign as campaign_example
from packages.flow.examples import policies, process_pool, run_log
from packages.flow.examples.plan_workflow import plan_workflow as plan_workflow_example
from sequence_extensions.flow import (
    RunLog,
    RunOptions,
    apply_override,
    execute_plan,
    jsonable,
    plan_document,
    plan_manifest,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
PLAN_ARTIFACTS = REPO_ROOT / "packages/flow/examples/plan_workflow/artifacts"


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
    assert records[-1]["status"] == "ok"

    # Every case failed its first attempt and succeeded on the retry.
    by_case = {}
    for record in RunLog.filter(records, record="node", node="simulate"):
        by_case.setdefault(Path(record["args"][0]["path"]).name, []).append(record["status"])
    assert by_case == {
        "c1.csv": ["error", "ok"],
        "c2.csv": ["error", "ok"],
        "c3.csv": ["error", "ok"],
        "c4.csv": ["error", "ok"],
    }

    # A returned Path is logged as path plus content hash, not payload.
    sim_ok = next(
        record for record in RunLog.filter(records, record="node", node="simulate", status="ok")
    )
    assert sim_ok["result"]["path"].endswith(".json")
    assert sim_ok["result"]["sha256"]
    assert "retried: 4 simulate attempts" in capsys.readouterr().out


def test_policies_example(tmp_path, capsys):
    result = policies.main(["--out", str(tmp_path)])

    assert result["retry"]["result"] == 3
    assert result["retry"]["statuses"] == ["error", "error", "ok"]
    assert result["defaults"]["result"] == 2
    assert result["defaults"]["statuses"] == ["error", "ok"]
    assert result["timeout"]["error"] == "NodeTimeoutError"
    assert result["timeout"]["node"] == "too_slow"
    assert result["timeout"]["statuses"] == ["timeout"]
    assert result["failure"]["error"] == "deliberate failure"
    assert result["failure"]["run_status"] == "error"
    assert result["failure"]["skip_reason"] == "dependency failed"
    assert result["run_timeout"]["error"] == "NodeTimeoutError"
    assert result["run_timeout"]["run_status"] == "timeout"
    assert result["run_timeout"]["run_end_status"] == "timeout"
    assert result["run_retry"]["result"] == 2
    assert result["run_retry"]["logs"] == 2
    # One log per whole-run attempt, each with its own run id.
    run_retry_ids = {
        RunLog.records(path)[0]["run_id"] for path in (tmp_path / "run-retry").glob("*.jsonl")
    }
    assert len(run_retry_ids) == 2
    out = capsys.readouterr().out
    assert "retries:     ['error', 'error', 'ok']" in out
    assert "run retries: 2 (2 logs)" in out


def test_run_log_example(tmp_path, capsys):
    result = run_log.main(["--out", str(tmp_path)])

    assert result["identical"] is True
    assert result["diff"] == {"equal": True, "only_left": [], "only_right": [], "changed": []}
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
    # three cases (2 + 4 + 6), scale overridden 1.0 -> 2.0 via the plan
    assert run.result == {"count": 3, "total": 24.0}
    # fixed_clock pins the run id
    assert run.run_id == "campaign-fixed"
    assert run.log.exists()

    doc = result["document"]
    assert doc["schema"] == "flow-plan/2"
    assert "root" not in doc
    assert doc["options"]["fixed_clock"] is True
    assert {entry["name"] for entry in doc["nodes"]} == {"score", "gather", "total"}

    # the before and after plan exports are written; diffing is external
    assert (out / "plan.json").exists()
    assert (out / "plan.override.json").exists()
    assert not (out / "diff.json").exists()

    # the manifest keeps the shape but strips every value
    manifest = json.loads((out / "plan.manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema"] == "flow-plan/2"
    assert "value" not in manifest["parameters"][0]
    for entry in manifest["nodes"]:
        for p in entry["params"]:
            assert "value" not in p

    # the override reached the node through the plan's node parameters
    assert result["overridden"]["nodes"][0]["params"][1]["value"] == 2.0

    records = RunLog.records(run.log)
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "ok"

    out = capsys.readouterr().out
    assert "nodes:     ['score', 'score', 'score', 'gather', 'total']" in out
    assert "status:  ok" in out


def test_plan_workflow_committed_artifacts_are_current(tmp_path, monkeypatch):
    """The committed documents and log match a fresh, fixed-clock generation."""
    monkeypatch.chdir(REPO_ROOT)
    cases = Path("packages/flow/examples/plan_workflow/artifacts/cases")
    document = plan_document(
        plan_workflow_example.campaign,
        cases,
        options=RunOptions(fixed_clock=True),
    )
    overridden = apply_override(
        document, {"nodes": [{"name": "score", "params": [{"name": "scale", "value": 2.0}]}]}
    )

    assert json.loads((PLAN_ARTIFACTS / "plan.json").read_text(encoding="utf-8")) == jsonable(
        document
    )
    assert json.loads(
        (PLAN_ARTIFACTS / "plan.manifest.json").read_text(encoding="utf-8")
    ) == jsonable(plan_manifest(document))
    assert json.loads(
        (PLAN_ARTIFACTS / "plan.override.json").read_text(encoding="utf-8")
    ) == jsonable(overridden)
    assert [
        entry["params"][1]["value"] for entry in overridden["nodes"] if entry["name"] == "score"
    ] == [2.0, 2.0, 2.0]

    run = execute_plan(plan_workflow_example.campaign, overridden, log=tmp_path)
    assert run.log.read_bytes() == (PLAN_ARTIFACTS / "logs/campaign-fixed.jsonl").read_bytes()


def test_process_pool_example(tmp_path, capsys):
    result = process_pool.main(["--out", str(tmp_path), "--size", "200000"])

    assert result["run"].status == "ok"
    assert len(result["result"]) == 4
    assert len(set(result["result"])) == 1
    assert result["result"][0] > 0
    assert result["workers"]
    assert all(worker.startswith("proc-") for worker in result["workers"])
    assert Path(result["log"]).exists()
    records = RunLog.records(result["log"])
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "ok"
    assert len(RunLog.filter(records, record="node", node="burn")) == 4
    assert "workers: ['proc-" in capsys.readouterr().out
