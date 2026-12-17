"""FlowExecutor cooperative cancellation (CP-056) and abandoned timeouts."""

from __future__ import annotations

import threading
import time

import pytest

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


def _records(log):
    return RunLog.records(log)


def test_cancel_before_run_returns_cancelled_complete_log(tmp_path):
    @node
    def leaf():
        return 1

    @node
    def root():
        return gather([leaf.submit() for _ in range(3)])

    stop = threading.Event()
    stop.set()
    with FlowExecutor(max_workers=2, log=tmp_path) as flow:
        graph = flow.construct(root)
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
        return gather([slow.submit(i) for i in range(4)])

    stop = threading.Event()
    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        graph = flow.construct(root)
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
        return leaf.submit()

    with FlowExecutor(log=None) as flow:
        g1 = flow.construct(root)
        g2 = flow.construct(root)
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
        return slow.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        graph = flow.construct(root)
        with pytest.raises(TimeoutError):
            flow.run(graph)
        recs = _records(next(tmp_path.glob("*.jsonl")))
        assert recs[-1]["record"] == "run_end"


def test_failed_dependency_error_walks_plain_futures_and_skips_non_futures():
    import concurrent.futures

    from sequence_extensions.flow._internal.execution.cancellation import Cancellation
    from sequence_extensions.futures import GraphFuture

    cause = ValueError("root cause")
    failing = concurrent.futures.Future()
    failing.set_exception(cause)
    outer = GraphFuture(lambda: None)
    outer.dependencies = [42, failing]
    assert Cancellation.failed_dependency_error(outer) is cause


def test_failed_dependency_error_descends_cancelled_graph_and_dedupes_seen():
    import concurrent.futures

    from sequence_extensions.flow._internal.execution.cancellation import Cancellation
    from sequence_extensions.futures import GraphFuture

    pending = concurrent.futures.Future()
    success = concurrent.futures.Future()
    success.set_result(1)
    cancelled_plain = concurrent.futures.Future()
    assert cancelled_plain.cancel()

    deep_cause = RuntimeError("deep failure")
    deep = concurrent.futures.Future()
    deep.set_exception(deep_cause)
    cancelled_graph = GraphFuture(lambda: None)
    cancelled_graph.dependencies = [deep]
    assert cancelled_graph.future.cancel()

    outer = GraphFuture(lambda: None)
    outer.dependencies = [
        pending,
        success,
        cancelled_plain,
        cancelled_plain,
        cancelled_graph,
    ]
    assert Cancellation.failed_dependency_error(outer) is deep_cause

    quiet = GraphFuture(lambda: None)
    quiet.dependencies = [pending, success, cancelled_plain]
    assert Cancellation.failed_dependency_error(quiet) is None
