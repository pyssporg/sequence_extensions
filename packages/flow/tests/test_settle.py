"""Settle/drain: the log is complete when run() returns."""

from __future__ import annotations

import time

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


def _node_records(log):
    return [r for r in RunLog.records(log) if r["record"] == "node"]


def test_returned_future_settles_before_run_end(tmp_path):
    @node
    def slow():
        time.sleep(0.05)
        return 1

    @node
    def composite():
        return slow()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, composite))
    assert run.result == 1
    records = RunLog.records(run.log)
    assert records[-1]["record"] == "run_end"
    node_records = [r for r in records if r["record"] == "node"]
    composite_rec = next(r for r in node_records if r.get("node") == "composite")
    slow_rec = next(r for r in node_records if r.get("node") == "slow")
    assert composite_rec["status"] == "ok" and slow_rec["status"] == "ok"
    assert records.index(composite_rec) < len(records) - 1


def test_fast_slow_and_gathered_nodes_are_all_logged(tmp_path):
    @node
    def fast():
        return 1

    @node
    def slow():
        time.sleep(0.05)
        return 2

    @node
    def root():
        return gather([fast(), slow()])

    with FlowExecutor(max_workers=2, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    assert run.result == [1, 2]
    nodes = {r["node"]: r["status"] for r in _node_records(run.log)}
    assert nodes == {"root": "ok", "fast": "ok", "slow": "ok"}


def test_dropped_submit_handle_is_not_executed_and_logs_no_node_record(tmp_path):
    calls = []

    @node
    def dropped():
        calls.append("ran")
        return 1

    @node
    def root():
        dropped()
        return 2

    with FlowExecutor(max_workers=2, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    assert run.status == "ok" and run.result == 2
    assert calls == []
    assert [r["node"] for r in _node_records(run.log)] == ["root"]


def test_retried_attempts_are_all_recorded(tmp_path):
    calls = {"n": 0}

    @node(retries=2, retry_delay_seconds=0.01)
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("no")
        return "ok"

    @node
    def root():
        return flaky()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    records = [r for r in _node_records(run.log) if r["node"] == "flaky"]
    assert [(r["attempt"], r["status"]) for r in records] == [
        (1, "error"),
        (2, "error"),
        (3, "ok"),
    ]
    assert run.result == "ok"


def test_graph_records_match_written_log(tmp_path):
    @node
    def leaf():
        return 1

    @node
    def root():
        return leaf()

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, root)
        run = flow.run(graph)
    assert graph.records == RunLog.records(run.log)


def test_child_own_timeout_propagates_timeout_error_to_parent(tmp_path):
    @node(timeout=0.05)
    def slow():
        time.sleep(0.3)
        return 1

    @node
    def root():
        return slow()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(construct_node(flow, root))
    records = RunLog.records(next(tmp_path.glob("*.jsonl")))
    node_records = [r for r in records if r["record"] == "node"]
    root_rec = next(r for r in node_records if r["node"] == "root")
    slow_rec = next(r for r in node_records if r["node"] == "slow")
    assert slow_rec["status"] == "timeout"
    assert slow_rec["error"]["type"] == "TimeoutError"
    assert root_rec["status"] == "error"
    assert root_rec["error"]["type"] == "TimeoutError"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "error"
    assert records[-1]["error"]["type"] == "TimeoutError"


def test_parent_timeout_does_not_bound_returned_child(tmp_path):
    @node
    def slow():
        time.sleep(0.1)
        return 1

    @node(timeout=0.05)
    def root():
        return slow()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    assert run.status == "ok" and run.result == 1
    statuses = {r["node"]: r["status"] for r in _node_records(run.log)}
    assert statuses == {"root": "ok", "slow": "ok"}
