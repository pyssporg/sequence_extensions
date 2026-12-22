"""FlowExecutor cooperative cancellation (CP-056) and abandoned timeouts."""

from __future__ import annotations

import concurrent.futures
import threading
import time

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


def _records(log):
    return RunLog.records(log)


def test_cancel_before_run_returns_cancelled_complete_log(tmp_path):
    @node
    def leaf():
        return 1

    @node
    def root():
        return gather([leaf() for _ in range(3)])

    stop = threading.Event()
    stop.set()
    with FlowExecutor(max_workers=2, log=tmp_path) as flow:
        graph = construct_node(flow, root)
        run = flow.run(graph, cancel=stop)
    assert run.status == "cancelled"
    assert run.error is None
    recs = _records(run.log)
    assert recs[0]["record"] == "run_start"
    assert recs[-1]["record"] == "run_end" and recs[-1]["status"] == "cancelled"
    assert all(r["status"] in {"skipped", "cancelled"} for r in recs if r["record"] == "node")


def test_cancel_during_run_stops_new_work_and_does_not_raise(tmp_path):
    started = threading.Event()
    release = threading.Event()

    @node
    def slow(i):
        started.set()
        release.wait(5)
        return i

    @node
    def root():
        return gather([slow(i) for i in range(4)])

    stop = threading.Event()
    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        graph = construct_node(flow, root)
        result = {}

        def target():
            result["run"] = flow.run(graph, cancel=stop)

        t = threading.Thread(target=target)
        t.start()
        assert started.wait(2)
        stop.set()
        time.sleep(0.05)
        release.set()
        t.join(5)
        assert not t.is_alive()
    run = result["run"]
    assert run.status == "cancelled"
    recs = _records(run.log)
    assert recs[-1]["status"] == "cancelled"
    node_recs = [r for r in recs if r["record"] == "node"]
    assert any(r["status"] == "cancelled" for r in node_recs)
    assert any(r["status"] == "skipped" for r in node_recs)


def test_cancel_affects_only_that_run(tmp_path):
    stop_one = threading.Event()

    @node
    def leaf():
        return 1

    @node
    def root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        g1 = construct_node(flow, root)
        g2 = construct_node(flow, root)
        stop_one.set()
        r1 = flow.run(g1, cancel=stop_one)
        r2 = flow.run(g2)
    assert r1.status == "cancelled"
    assert r2.status == "ok" and r2.result == 1


def test_run_after_timed_out_node_still_works(tmp_path):
    @node(timeout=0.05)
    def slow():
        time.sleep(0.3)
        return 1

    @node
    def root():
        return slow()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        graph = construct_node(flow, root)
        with pytest.raises(TimeoutError):
            flow.run(graph)
        recs = _records(next(tmp_path.glob("*.jsonl")))
        assert recs[-1]["record"] == "run_end"


def test_failure_origin_walks_cancelled_graph():
    from sequence_extensions.futures import (
        RecursiveFuture,
        RecursiveGraph,
        RecursivePool,
    )

    cause = ValueError("root cause")

    def bad():
        raise cause

    failed = RecursiveFuture(bad)
    middle = RecursiveFuture(lambda value: value, failed)
    outer = RecursiveFuture(lambda value: value, middle)
    with RecursivePool(2) as pool:
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(outer, timeout=2)
    origin = RecursiveGraph(outer).failure_origin(outer)
    assert origin is not None
    assert origin.step is failed and origin.error is cause


def test_direct_cancellation_has_no_failure_origin():
    from sequence_extensions.futures import RecursiveFuture, RecursiveGraph

    node = RecursiveFuture(lambda: 1)
    node.cancel()
    assert RecursiveGraph(node).failure_origin(node) is None


def test_cancel_during_condition_wait_completes_run_before_gated_body_releases(tmp_path):
    started = threading.Event()
    release = threading.Event()

    @node
    def gated():
        started.set()
        release.wait(5)
        return 1

    @node
    def root():
        return gated()

    stop = threading.Event()
    flow = FlowExecutor(max_workers=2, log=tmp_path)
    result = {}
    done = threading.Event()

    def target():
        try:
            result["run"] = flow.run(construct_node(flow, root), cancel=stop)
        finally:
            done.set()

    thread = threading.Thread(target=target)
    thread.start()
    try:
        assert started.wait(2)
        stop.set()
        assert done.wait(2), "cancelled run did not wake from condition wait"
        assert not release.is_set()
    finally:
        release.set()
        thread.join(3)
        flow.close_owned_pool()
    assert not thread.is_alive()
    run = result["run"]
    assert run.status == "cancelled" and run.error is None
    recs = _records(run.log)
    assert recs[0]["record"] == "run_start"
    assert recs[-1]["record"] == "run_end" and recs[-1]["status"] == "cancelled"
    node_recs = [r for r in recs if r["record"] == "node"]
    assert any(r["node"] == "gated" and r["status"] == "cancelled" for r in node_recs)
