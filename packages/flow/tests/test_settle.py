"""Settle/drain: the log is complete when run() returns."""

from __future__ import annotations

import concurrent.futures
import time

import pytest

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.futures import RecursivePool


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


def test_dispatch_failure_of_detached_work_logs_skipped_dispatch_failed(tmp_path):
    class FailingDispatchPool(RecursivePool):
        def submit(self, graph_future):
            if graph_future.name == "child":
                raise RuntimeError("dispatch broke")
            return super().submit(graph_future)

    @node
    def source():
        return 1

    @node
    def child(x):
        return x

    @node
    def root():
        u = source.submit()
        child.submit(u)
        return "ok"

    with FailingDispatchPool(max_workers=1) as pool:
        with FlowExecutor(pool=pool, log=tmp_path) as flow:
            run = flow.run(flow.construct(root))
    assert run.status == "ok" and run.result == "ok"
    records = RunLog.records(run.log)
    child_rec = next(r for r in records if r.get("node") == "child")
    assert child_rec["status"] == "skipped"
    assert child_rec["reason"] == "dispatch failed"
    assert child_rec["error"]["message"] == "dispatch broke"


def test_returned_future_timeout_settles_pending_node(tmp_path):
    @node
    def slow():
        time.sleep(0.3)
        return 1

    @node(timeout=0.05)
    def root():
        return slow.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(flow.construct(root))
    records = RunLog.records(next(tmp_path.glob("*.jsonl")))
    root_rec = next(
        r for r in records if r["record"] == "node" and r.get("node") == "root"
    )
    assert root_rec["status"] == "timeout"
    assert root_rec["error"]["type"] == "TimeoutError"


def test_returned_plain_future_timeout_logs_timeout_error(tmp_path):
    @node(timeout=0.05)
    def root():
        return concurrent.futures.Future()

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(flow.construct(root))
    records = RunLog.records(next(tmp_path.glob("*.jsonl")))
    root_rec = next(r for r in records if r.get("record") == "node" and r.get("node") == "root")
    assert root_rec["status"] == "timeout"
    assert root_rec["attempt"] == 1
    assert root_rec["error"] == {
        "type": "TimeoutError",
        "message": "attempt 1 exceeded 0.05 s",
    }
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "error"
    assert records[-1]["error"]["type"] == "TimeoutError"


def test_returned_gather_timeout_logs_timeout_error(tmp_path):
    @node
    def slow():
        time.sleep(0.3)
        return 1

    @node(timeout=0.05)
    def root():
        return gather([slow.submit()])

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(flow.construct(root))
    records = RunLog.records(next(tmp_path.glob("*.jsonl")))
    node_records = [r for r in records if r.get("record") == "node"]
    root_rec = next(r for r in node_records if r["node"] == "root")
    slow_rec = next(r for r in node_records if r["node"] == "slow")
    assert root_rec["status"] == "timeout"
    assert root_rec["error"]["type"] == "TimeoutError"
    assert slow_rec["status"] == "cancelled"
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "error"
    assert records[-1]["error"]["type"] == "TimeoutError"
