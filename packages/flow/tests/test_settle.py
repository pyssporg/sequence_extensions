"""Settle/drain: the log is complete when run() returns."""

from __future__ import annotations

import time

from sequence_extensions.flow import FlowExecutor, RunLog, node


def _node_records(log):
    return [r for r in RunLog.records(log) if r["record"] == "node"]


def test_returned_future_settles_before_run_end(tmp_path):
    @node
    def slow():
        time.sleep(0.05)
        return 1

    @node
    def composite():
        return slow.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(flow.construct(composite))
    assert run.result == 1
    records = RunLog.records(run.log)
    assert records[-1]["record"] == "run_end"
    node_records = [r for r in records if r["record"] == "node"]
    composite_rec = next(r for r in node_records if r.get("node") == "composite")
    slow_rec = next(r for r in node_records if r.get("node") == "slow")
    assert composite_rec["status"] == "ok" and slow_rec["status"] == "ok"
    assert records.index(composite_rec) < len(records) - 1


def test_fast_slow_and_fire_and_forget_nodes_are_all_drained(tmp_path):
    @node
    def fast():
        return 1

    @node
    def slow():
        time.sleep(0.05)
        return 2

    @node
    def root():
        fast.submit()
        slow.submit()
        return 3

    with FlowExecutor(max_workers=2, log=tmp_path) as flow:
        run = flow.run(flow.construct(root))
    assert run.result == 3
    nodes = {r["node"]: r["status"] for r in _node_records(run.log)}
    assert nodes == {"root": "ok", "fast": "ok", "slow": "ok"}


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
        return flaky.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(flow.construct(root))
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
        return leaf.submit()

    with FlowExecutor(log=tmp_path) as flow:
        graph = flow.construct(root)
        run = flow.run(graph)
    assert graph.records == RunLog.records(run.log)
