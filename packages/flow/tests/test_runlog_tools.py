"""Tests for the run-log reading toolkit: filter and summarize."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import RunLog
from sequence_extensions.flow._internal.recording.runlog import SCHEMA_VERSION

_UNSET = object()


def _write_log(tmp_path, name, records):
    """Write records as raw JSON lines — full control over every field."""
    path = tmp_path / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return path


def _run_start(run_id, *, seq=1, node="campaign", args=("cases/",), version="3.0.0"):
    return {
        "seq": seq,
        "schema": SCHEMA_VERSION,
        "record": "run_start",
        "run_id": run_id,
        "node": node,
        "attempt": 1,
        "started": "2026-10-14T10:00:00+00:00",
        "version": version,
        "args": list(args),
        "kwargs": {},
    }


def _node(
    run_id,
    name,
    attempt,
    status,
    *,
    seq,
    path=None,
    instance=1,
    parent_attempt=None,
    duration_ms=10,
    worker="w1",
    args=("a.csv",),
    result=_UNSET,
    error=_UNSET,
):
    rec = {
        "seq": seq,
        "schema": SCHEMA_VERSION,
        "record": "node",
        "run_id": run_id,
        "node": name,
        "path": list(path or [name]),
        "instance": instance,
        "attempt": attempt,
        "parent_attempt": parent_attempt,
        "status": status,
        "dependencies": [],
        "args": list(args),
        "kwargs": {},
        "start": "2026-10-14T10:00:00+00:00",
        "end": "2026-10-14T10:00:01+00:00",
        "duration_ms": duration_ms,
        "worker": worker,
    }
    if result is not _UNSET:
        rec["result"] = result
    if error is not _UNSET:
        rec["error"] = error
    return rec


def _skip(
    run_id, name, *, seq, path=None, instance=1, parent_attempt=None, reason="dependency failed"
):
    return {
        "seq": seq,
        "schema": SCHEMA_VERSION,
        "record": "node",
        "run_id": run_id,
        "node": name,
        "path": list(path or [name]),
        "instance": instance,
        "attempt": 0,
        "parent_attempt": parent_attempt,
        "status": "skipped",
        "dependencies": [],
        "reason": reason,
    }


def _run_end(run_id, *, seq=99, status="ok", result=_UNSET, duration_ms=500):
    rec = {
        "seq": seq,
        "schema": SCHEMA_VERSION,
        "record": "run_end",
        "run_id": run_id,
        "status": status,
        "ended": "2026-10-14T10:00:05+00:00",
        "duration_ms": duration_ms,
    }
    if result is not _UNSET:
        rec["result"] = result
    return rec


def _campaign_log(run_id, *, args=("cases/",)):
    """A small realistic log: bookends, a root, one retried node, one skip."""
    return [
        _run_start(run_id, args=args),
        _node(
            run_id,
            "simulate",
            1,
            "error",
            seq=2,
            path=["campaign", "simulate"],
            parent_attempt=1,
            error={"type": "RuntimeError", "message": "solver crashed"},
        ),
        _node(
            run_id,
            "simulate",
            2,
            "ok",
            seq=3,
            path=["campaign", "simulate"],
            parent_attempt=1,
            result={"score": 1.0},
        ),
        _node(
            run_id,
            "evaluate",
            1,
            "ok",
            seq=4,
            path=["campaign", "evaluate"],
            parent_attempt=1,
            result={"passed": True},
        ),
        _skip(
            run_id,
            "report",
            seq=5,
            path=["campaign", "report"],
            parent_attempt=1,
        ),
        _node(
            run_id,
            "campaign",
            1,
            "ok",
            seq=6,
            path=["campaign"],
            result={"passed": True},
        ),
        _run_end(run_id, seq=7, result={"passed": True}),
    ]


def _retime(records, *, run_id="run-b", worker="OTHER", duration_ms=9999):
    """Same execution, different clocks: every timing field changed."""
    out = []
    for i, rec in enumerate(records, start=7):
        rec = dict(rec)
        rec["seq"] = 100 + i
        rec["run_id"] = run_id
        for field in ("start", "end", "started", "ended"):
            if field in rec:
                rec[field] = "2030-01-01T00:00:00+00:00"
        if "duration_ms" in rec:
            rec["duration_ms"] = duration_ms
        if "worker" in rec:
            rec["worker"] = worker
        out.append(rec)
    return out


# ---------------------------------------------------------------- #
# filter — selection
# ---------------------------------------------------------------- #
def test_filter_by_record_kind(tmp_path):
    recs = _campaign_log("run-a")
    path = _write_log(tmp_path, "a", recs)
    assert [r["node"] for r in RunLog.filter(path, record="node")] == [
        "simulate",
        "simulate",
        "evaluate",
        "report",
        "campaign",
    ]
    assert RunLog.filter(recs, record="run_start")[0]["node"] == "campaign"
    assert RunLog.filter(recs, record="run_end")[0]["status"] == "ok"


def test_filter_by_node_status_attempt_and_path():
    recs = _campaign_log("run-a")
    assert [r["attempt"] for r in RunLog.filter(recs, node="simulate")] == [1, 2]
    skips = RunLog.filter(recs, status="skipped")
    assert len(skips) == 1 and skips[0]["node"] == "report"
    errors = RunLog.filter(recs, record="node", status="error")
    assert len(errors) == 1 and errors[0]["node"] == "simulate"
    second = RunLog.filter(recs, node="simulate", attempt=2)
    assert len(second) == 1 and second[0]["status"] == "ok"
    by_path = RunLog.filter(recs, path=["campaign", "evaluate"])
    assert [r["node"] for r in by_path] == ["evaluate"]


def test_filter_constraints_combine_and_missing_fields_never_match():
    recs = _campaign_log("run-a")
    both = RunLog.filter(recs, record="node", status="ok")
    assert [r["node"] for r in both] == ["simulate", "evaluate", "campaign"]
    assert RunLog.filter(recs, attempt=1, status="ok") == [
        r for r in recs if r.get("attempt") == 1 and r.get("status") == "ok"
    ]


def test_filter_no_match_and_order_preserved():
    recs = _campaign_log("run-a")
    assert RunLog.filter(recs, node="nope") == []
    assert RunLog.filter(recs, record="node") == recs[1:6]


def test_filter_accepts_path_and_records(tmp_path):
    recs = _campaign_log("run-a")
    path = _write_log(tmp_path, "a", recs)
    assert RunLog.filter(path, record="node") == RunLog.filter(recs, record="node")


def test_filter_rejects_other_input_types():
    with pytest.raises(TypeError, match="log path or a record list"):
        RunLog.filter(42)


# ---------------------------------------------------------------- #
# summarize — the compact account
# ---------------------------------------------------------------- #
def test_summarize_full_run(tmp_path):
    path = _write_log(tmp_path, "a", _campaign_log("run-a"))
    out = RunLog.summarize(path)
    assert out["node"] == "campaign"
    assert out["run_id"] == "run-a"
    assert out["status"] == "ok"
    assert [n["node"] for n in out["nodes"]] == [
        "simulate",
        "evaluate",
        "report",
        "campaign",
    ]
    simulate = out["nodes"][0]
    assert simulate["path"] == ["campaign", "simulate"]
    assert simulate["attempts"] == 2
    assert simulate["statuses"] == ["error", "ok"]
    assert simulate["status"] == "ok"
    assert simulate["duration_ms"] == 20


def test_summarize_skips_are_not_attempts():
    out = RunLog.summarize(_campaign_log("run-a"))
    report = next(n for n in out["nodes"] if n["node"] == "report")
    assert report["attempts"] == 0
    assert report["statuses"] == ["skipped"]
    assert report["status"] == "skipped"
    assert report["duration_ms"] == 0


def test_summarize_interrupted_run_has_no_verdict():
    out = RunLog.summarize(_campaign_log("run-a")[:4])
    assert "status" not in out
    assert out["nodes"]


def test_summarize_empty_log(tmp_path):
    assert RunLog.summarize(_write_log(tmp_path, "empty", [])) == {"nodes": []}


def test_summarize_output_is_jsonable():
    out = RunLog.summarize(_campaign_log("run-a"))
    assert json.loads(json.dumps(out)) == out


# ---------------------------------------------------------------- #
# Real runs: the toolkit over logs the engine actually wrote
# ---------------------------------------------------------------- #
def _run_campaign(runs_dir, *, fail_first=False):
    from sequence_extensions.flow import FlowExecutor, gather, node

    seen = {}

    @node(retries=1)
    def stage(x):
        if fail_first and x == 1:
            seen[x] = seen.get(x, 0) + 1
            if seen[x] == 1:
                raise RuntimeError("boom")
        return x + 1

    @node
    def combine(x, bias):
        return x + bias

    @node
    def mini(items):
        firsts = [stage(x) for x in items]
        return gather([combine(f, 10) for f in firsts])

    with FlowExecutor(log=str(runs_dir), name="mini") as flow:
        run = flow.run(construct_node(flow, mini, [1, 2, 3]))
    logs = list(Path(runs_dir).glob("*.jsonl"))
    assert len(logs) == 1
    return logs[0], run.result


def test_two_real_runs_summarize_and_filter(tmp_path):
    log_a, result_a = _run_campaign(tmp_path / "a")
    log_b, result_b = _run_campaign(tmp_path / "b")
    assert result_a == result_b == [12, 13, 14]
    out = RunLog.summarize(log_a)
    assert out["node"] == "mini" and out["status"] == "ok"
    assert [n["node"] for n in out["nodes"]] == ["stage", "combine", "mini"]
    assert out["nodes"][0]["attempts"] == 3
    assert out["nodes"][0]["statuses"] == ["ok"] * 3
    assert json.loads(json.dumps(out)) == out
    errors = RunLog.filter(log_a, status="error")
    assert errors == []
    attempts = RunLog.filter(log_a, record="node", attempt=1)
    assert len(attempts) == 7
    assert all(r["node"] in ("stage", "combine", "mini") for r in attempts)


def test_real_run_with_a_retry_is_visible_in_summary(tmp_path):
    log_a, _ = _run_campaign(tmp_path / "a", fail_first=True)
    out = RunLog.summarize(log_a)
    stage = next(n for n in out["nodes"] if n["node"] == "stage")
    assert stage["attempts"] == 4
    assert stage["statuses"].count("error") == 1
    errors = RunLog.filter(log_a, record="node", status="error")
    assert len(errors) == 1 and errors[0]["node"] == "stage"
