"""FlowExecutor cooperative cancellation (CP-056) and abandoned timeouts."""

from __future__ import annotations

import concurrent.futures
import threading
import time

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.flow._internal.execution.finalize import Finalize
from sequence_extensions.futures import (
    BusyStepError,
    Evaluation,
    RecursiveFuture,
    RecursivePool,
)


def _records(log):
    return RunLog.records(log)


def test_cancel_before_run_returns_cancelled_complete_log(tmp_path, monkeypatch):
    @node
    def leaf():
        return 1

    @node
    def root():
        return gather([leaf() for _ in range(3)])

    def unexpected_submit(*args, **kwargs):
        raise AssertionError("pre-submit cancellation must not submit an evaluation")

    monkeypatch.setattr(RecursivePool, "submit", unexpected_submit)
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
    root_record = next(r for r in node_recs if r["node"] == "root")
    assert root_record["status"] == "cancelled" and root_record["attempt"] == 1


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


def test_cancel_during_condition_wait_completes_run_before_gated_body_releases(
    tmp_path, monkeypatch
):
    started = threading.Event()
    release = threading.Event()
    future_cancel_calls = []
    evaluation_cancel_calls = []
    original_future_cancel = RecursiveFuture.cancel
    original_evaluation_cancel = Evaluation.cancel

    def record_future_cancel(future):
        future_cancel_calls.append(future)
        return original_future_cancel(future)

    def record_evaluation_cancel(evaluation):
        result = original_evaluation_cancel(evaluation)
        evaluation_cancel_calls.append(result)
        return result

    monkeypatch.setattr(RecursiveFuture, "cancel", record_future_cancel)
    monkeypatch.setattr(Evaluation, "cancel", record_evaluation_cancel)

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
        assert evaluation_cancel_calls == [True]
        assert future_cancel_calls == []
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


def test_stop_during_submit_hands_off_to_registered_evaluation(monkeypatch):
    entered_submit = threading.Event()
    finish_submit = threading.Event()
    release = threading.Event()
    original_submit = RecursivePool.submit

    def paused_submit(pool, graph_future, *, force=False):
        entered_submit.set()
        assert finish_submit.wait(2)
        return original_submit(pool, graph_future, force=force)

    monkeypatch.setattr(RecursivePool, "submit", paused_submit)

    @node
    def gated():
        release.wait(5)
        return 1

    @node
    def root():
        return gated()

    stop = threading.Event()
    flow = FlowExecutor(max_workers=1, log=None)
    graph = construct_node(flow, root)
    result = {}
    done = threading.Event()

    def target():
        try:
            result["run"] = flow.run(graph, cancel=stop)
        finally:
            done.set()

    thread = threading.Thread(target=target)
    thread.start()
    try:
        assert entered_submit.wait(2)
        stop.set()
        finish_submit.set()
        assert done.wait(2), "stop between submit and registration was lost"
    finally:
        finish_submit.set()
        release.set()
        thread.join(3)
        flow.close_owned_pool()
    assert result["run"].status == "cancelled"


def test_cancel_stops_retries_without_waiting_for_active_body(tmp_path):
    attempts = []
    second_started = threading.Event()
    release = threading.Event()

    @node(retries=4, retry_delay_seconds=0.05)
    def flaky():
        attempts.append(len(attempts) + 1)
        if len(attempts) == 2:
            second_started.set()
            release.wait(5)
        raise RuntimeError(f"attempt {len(attempts)}")

    @node
    def root():
        return flaky()

    stop = threading.Event()
    flow = FlowExecutor(max_workers=1, log=tmp_path)
    graph = construct_node(flow, root)
    result = {}
    done = threading.Event()

    def target():
        try:
            result["run"] = flow.run(graph, cancel=stop)
        finally:
            done.set()

    thread = threading.Thread(target=target)
    thread.start()
    try:
        assert second_started.wait(2)
        stop.set()
        assert done.wait(2), "cancellation waited for the active attempt"
        assert not release.is_set()
        assert attempts == [1, 2]
    finally:
        release.set()
        thread.join(3)
        time.sleep(0.2)
        flow.close_owned_pool()
    assert not thread.is_alive()
    assert attempts == [1, 2], "abandoned active attempt started another retry"
    assert result["run"].status == "cancelled"
    records = _records(result["run"].log)
    flaky_records = [
        r for r in records if r["record"] == "node" and r.get("node") == "flaky"
    ]
    assert [r["status"] for r in flaky_records] == ["error", "cancelled"]
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "cancelled"


def test_same_graph_rerun_is_rejected_until_abandoned_body_exits():
    started = threading.Event()
    release = threading.Event()
    exited = threading.Event()

    @node
    def gated():
        started.set()
        try:
            release.wait(5)
            return 1
        finally:
            exited.set()

    @node
    def root():
        return gated()

    stop = threading.Event()
    flow = FlowExecutor(max_workers=2, log=None)
    graph = construct_node(flow, root)
    first_result = {}
    first_done = threading.Event()
    second_errors = []
    second_done = threading.Event()

    def first_target():
        try:
            first_result["run"] = flow.run(graph, cancel=stop)
        finally:
            first_done.set()

    def second_target():
        try:
            flow.run(graph)
        except BaseException as exc:
            second_errors.append(exc)
        finally:
            second_done.set()

    first_thread = threading.Thread(target=first_target)
    second_thread = threading.Thread(target=second_target)
    first_thread.start()
    try:
        assert started.wait(2)
        stop.set()
        assert first_done.wait(2)
        second_thread.start()
        assert second_done.wait(1), "same-graph rerun overlapped abandoned Python"
        assert len(second_errors) == 1 and isinstance(second_errors[0], BusyStepError)
        assert not exited.is_set()
    finally:
        release.set()
        first_thread.join(3)
        second_thread.join(3)
        assert exited.wait(2)

    deadline = time.monotonic() + 2
    while True:
        try:
            rerun = flow.run(graph)
            break
        except BusyStepError:
            if time.monotonic() >= deadline:
                flow.close_owned_pool()
                raise
            time.sleep(0.01)
    flow.close_owned_pool()
    assert first_result["run"].status == "cancelled"
    assert rerun.status == "ok" and rerun.result == 1


def test_active_cancellation_leaves_concurrent_run_untouched():
    started = threading.Event()
    release = threading.Event()

    @node
    def gated():
        started.set()
        release.wait(5)
        return 1

    @node
    def other():
        return 2

    @node
    def first_root():
        return gated()

    stop = threading.Event()
    flow = FlowExecutor(max_workers=2, log=None)
    first_graph = construct_node(flow, first_root)
    second_graph = construct_node(flow, other)
    first_result = {}
    first_done = threading.Event()

    def target():
        try:
            first_result["run"] = flow.run(first_graph, cancel=stop)
        finally:
            first_done.set()

    thread = threading.Thread(target=target)
    thread.start()
    try:
        assert started.wait(2)
        stop.set()
        assert first_done.wait(2)
        second = flow.run(second_graph)
        assert second.status == "ok" and second.result == 2
        assert not release.is_set()
    finally:
        release.set()
        thread.join(3)
        flow.close_owned_pool()
    assert first_result["run"].status == "cancelled"


def test_completed_evaluation_wins_over_late_stop_during_finalization(monkeypatch):
    entered_finalize = threading.Event()
    finish_finalize = threading.Event()
    observed = {}
    original = Finalize.finalize_run

    def paused_finalize(graph, pass_, *, run_failed=False):
        observed["pass"] = pass_
        entered_finalize.set()
        assert finish_finalize.wait(2)
        return original(graph, pass_, run_failed=run_failed)

    monkeypatch.setattr(Finalize, "finalize_run", paused_finalize)

    @node
    def root():
        return 7

    stop = threading.Event()
    flow = FlowExecutor(log=None)
    graph = construct_node(flow, root)
    result = {}
    done = threading.Event()

    def target():
        try:
            result["run"] = flow.run(graph, cancel=stop)
        finally:
            done.set()

    thread = threading.Thread(target=target)
    thread.start()
    try:
        assert entered_finalize.wait(2)
        stop.set()
        deadline = time.monotonic() + 0.2
        while time.monotonic() < deadline:
            if observed["pass"].ctx.cancelled.is_set():
                break
            time.sleep(0.005)
    finally:
        finish_finalize.set()
        thread.join(3)
        flow.close_owned_pool()
    assert done.is_set() and not thread.is_alive()
    assert result["run"].status == "ok"
    assert result["run"].result == 7


def test_finalize_error_is_not_rewritten_by_concurrent_stop(monkeypatch):
    stop = threading.Event()

    def failing_finalize(graph, pass_, *, run_failed=False):
        stop.set()
        return None, ValueError("finalize failed")

    monkeypatch.setattr(Finalize, "finalize_run", failing_finalize)

    @node
    def root():
        return 1

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        with pytest.raises(ValueError, match="finalize failed") as excinfo:
            flow.run(graph, cancel=stop)
    assert excinfo.value.run.status == "error"


def test_submit_error_is_not_rewritten_by_concurrent_stop(monkeypatch):
    stop = threading.Event()

    def failing_submit(*args, **kwargs):
        stop.set()
        raise ValueError("dispatch failed")

    monkeypatch.setattr(RecursivePool, "submit", failing_submit)

    @node
    def root():
        return 1

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        with pytest.raises(ValueError, match="dispatch failed") as excinfo:
            flow.run(graph, cancel=stop)
    assert excinfo.value.run.status == "error"


@pytest.mark.parametrize("verdict", ["cancelled", "ok", "error"])
def test_same_graph_finalization_excludes_rerun_without_losing_records(
    monkeypatch, tmp_path, verdict
):
    first_entered = threading.Event()
    release_first = threading.Event()
    original = Finalize.finalize_run
    finalize_calls = 0

    def paused_finalize(graph, pass_, *, run_failed=False):
        nonlocal finalize_calls
        finalize_calls += 1
        if finalize_calls == 1:
            first_entered.set()
            assert release_first.wait(5)
        return original(graph, pass_, run_failed=run_failed)

    monkeypatch.setattr(Finalize, "finalize_run", paused_finalize)

    @node
    def campaign():
        if verdict == "error":
            raise ValueError("campaign failed")
        return 1

    @node
    def other():
        return 2

    flow = FlowExecutor(log=tmp_path)
    graph = construct_node(flow, campaign)
    other_graph = construct_node(flow, other)
    stop = threading.Event()
    if verdict == "cancelled":
        stop.set()
    first = {}
    second = {}

    def first_target():
        try:
            first["run"] = flow.run(graph, cancel=stop)
        except BaseException as exc:
            first["error"] = exc

    thread = threading.Thread(target=first_target)
    thread.start()
    try:
        assert first_entered.wait(2)
        try:
            second["run"] = flow.run(graph)
        except BaseException as exc:
            second["error"] = exc
        try:
            second["other"] = flow.run(other_graph)
        except BaseException as exc:
            second["other_error"] = exc
    finally:
        release_first.set()
        thread.join(5)
        flow.close_owned_pool()

    assert not thread.is_alive()
    assert "other_error" not in second
    assert second["other"].status == "ok" and second["other"].result == 2

    first_run = first["run"] if "run" in first else first["error"].run
    assert first_run.status == verdict
    records = RunLog.records(first_run.log)
    node_records = [r for r in records if r["record"] == "node"]
    assert len(node_records) == 1, f"first run lost its logical node record: {records}"
    expected = {"cancelled": "skipped", "ok": "ok", "error": "error"}[verdict]
    assert node_records[0]["node"] == "campaign"
    assert node_records[0]["status"] == expected
    if verdict == "cancelled":
        assert node_records[0]["reason"] == "cancelled"
    assert isinstance(second.get("error"), RuntimeError)
    assert "already active for this graph" in str(second["error"])


def test_reentrant_same_graph_run_is_rejected_without_deadlock(monkeypatch):
    flow = FlowExecutor(log=None)
    original = Finalize.finalize_run

    @node
    def campaign():
        return 1

    graph = construct_node(flow, campaign)

    def reentrant_finalize(graph, pass_, *, run_failed=False):
        with pytest.raises(RuntimeError, match="already active for this graph"):
            flow.run(graph)
        return original(graph, pass_, run_failed=run_failed)

    monkeypatch.setattr(Finalize, "finalize_run", reentrant_finalize)
    try:
        run = flow.run(graph)
    finally:
        flow.close_owned_pool()
    assert run.status == "ok" and run.result == 1
