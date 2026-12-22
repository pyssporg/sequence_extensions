"""Process-backed node attempts through FlowExecutor(process_workers=...)."""

from __future__ import annotations

import os
import pickle
import threading
import time
from pathlib import Path

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.futures import RecursivePool


def _read_log(log_dir):
    return RunLog.records(next(Path(log_dir).glob("*.jsonl")))


def _node_records(recs):
    return [r for r in recs if r["record"] == "node"]


@node(retries=0)
def _plain(x):
    return x * 2


@node(retries=2, retry_delay_seconds=0.01)
def _flaky(counter):
    path = Path(counter)
    n = int(path.read_text()) + 1
    path.write_text(str(n))
    if n <= 2:
        raise RuntimeError(f"flake {n}")
    return n


@node(retries=0)
def _boom(x):
    raise ValueError(f"bad {x}")


@node(retries=0, timeout=0.15)
def _slow_timeout(x):
    time.sleep(2.0)
    return x


@node(retries=0, timeout=0.15)
def _slow_then_mark(x, marker):
    time.sleep(0.35)
    Path(marker).write_text("body ran")
    return x


@node(retries=1)
def _active_process(marker):
    Path(marker).write_text("started")
    time.sleep(0.6)
    Path(f"{marker}.late").write_text("late")
    return 1


@node(retries=0)
def _burn(n):
    total = 0
    for i in range(n):
        total += i * i
    return total


@node(retries=0)
def _child_direct(x):
    return _double_value(x) * 2


@node(retries=0)
def _calls_inside(x):
    return _plain(x)


@node(retries=0)
def _parent_of_calls(x):
    return _calls_inside(x)


@node(retries=0)
def _submits_inside():
    return _plain(1)


@node(retries=0)
def _kills_its_worker(x):
    os._exit(1)


def _double_value(x):
    return x * 2


@node(retries=0)
def _spawns_a_pool(values):
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=1) as pool:
        return list(pool.map(_double_value, values))


def test_process_worker_can_spawn_its_own_process_pool(tmp_path):
    # Regression: a grid-sweep node spawns nested workers from its own pool.
    @node
    def campaign():
        return _spawns_a_pool([1, 2, 3])

    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, campaign))
    assert run.result == [2, 4, 6]


def test_process_results_records_and_workers(tmp_path):
    @node
    def campaign():
        return gather([_plain(i) for i in range(4)])

    with FlowExecutor(process_workers=2, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, campaign))
    assert run.result == [0, 2, 4, 6]
    records = _read_log(tmp_path)
    nodes = _node_records(records)
    assert len(nodes) == 5
    assert all(n["status"] == "ok" for n in nodes)
    assert all(n["worker"].startswith("proc-") for n in nodes if n["node"] == "_plain")
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "ok"


def test_process_error_and_retry_records(tmp_path):
    @node
    def campaign():
        return _boom(1)

    with FlowExecutor(process_workers=1, log=tmp_path / "err") as flow:
        with pytest.raises(ValueError, match="bad 1"):
            flow.run(construct_node(flow, campaign))
    boom = next(r for r in _node_records(_read_log(tmp_path / "err")) if r["node"] == "_boom")
    assert boom["status"] == "error" and boom["error"]["type"] == "ValueError"

    counter = tmp_path / "flaky_counter"
    counter.write_text("0")

    @node
    def retry_root():
        return _flaky(str(counter))

    with FlowExecutor(process_workers=2, log=tmp_path / "flaky_logs") as flow:
        run = flow.run(construct_node(flow, retry_root))
    assert run.result == 3
    nodes = [r for r in _node_records(_read_log(tmp_path / "flaky_logs")) if r["node"] == "_flaky"]
    assert [n["status"] for n in nodes] == ["error", "error", "ok"]
    assert [n["attempt"] for n in nodes] == [1, 2, 3]
    assert counter.read_text() == "3"


def test_process_retry_success_is_not_a_failed_node(tmp_path):
    counter = tmp_path / "retry_counter"
    counter.write_text("0")

    @node
    def retry_root():
        return _flaky(str(counter))

    with FlowExecutor(process_workers=1, log=tmp_path / "logs") as flow:
        graph = construct_node(flow, retry_root)
        run = flow.run(graph)
        assert run.status == "ok" and run.result == 3
        assert run.failed_nodes == ()


def test_process_dependency_skip_and_direct_call(tmp_path):
    @node
    def campaign():
        a = _boom(1)
        return _plain(a)

    with FlowExecutor(process_workers=2, log=tmp_path / "dep") as flow:
        with pytest.raises(ValueError, match="bad 1"):
            flow.run(construct_node(flow, campaign))
    records = _node_records(_read_log(tmp_path / "dep"))
    plain = next(r for r in records if r["node"] == "_plain")
    assert plain["status"] == "skipped" and plain["reason"] == "dependency failed"

    @node
    def direct_root(x):
        return _child_direct(x)

    with FlowExecutor(process_workers=1, log=tmp_path / "direct") as flow:
        run = flow.run(construct_node(flow, direct_root, 2))
    assert run.result == 8


def test_process_timeout_kills_child_and_parent_writes_record(tmp_path):
    marker = tmp_path / "late-body"

    @node
    def timed():
        return _slow_then_mark(1, str(marker))

    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(construct_node(flow, timed))
    time.sleep(0.4)
    assert not marker.exists(), "timed-out process body survived its child kill"
    nodes = _node_records(_read_log(tmp_path))
    timed_rec = next(r for r in nodes if r["node"] == "_slow_then_mark")
    assert timed_rec["status"] == "timeout"
    assert timed_rec["attempt"] == 1
    assert timed_rec["error"]["type"] == "TimeoutError"
    assert timed_rec["policy"]["timeout"] == 0.15
    assert _read_log(tmp_path)[-1]["record"] == "run_end"


def test_active_process_cancellation_kills_child_and_leaves_stable_complete_log(tmp_path):
    marker = tmp_path / "active"
    stop = threading.Event()
    result = {}
    done = threading.Event()

    @node
    def campaign():
        return _active_process(str(marker))

    flow = FlowExecutor(process_workers=1, log=tmp_path)
    graph = construct_node(flow, campaign)

    def target():
        try:
            result["run"] = flow.run(graph, cancel=stop)
        finally:
            done.set()

    thread = threading.Thread(target=target)
    thread.start()
    try:
        deadline = time.monotonic() + 5
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert marker.exists(), "process body did not start"
        stop.set()
        assert done.wait(2), "active process cancellation did not return promptly"
        run = result["run"]
        assert run.status == "cancelled"
        records = RunLog.records(run.log)
        time.sleep(0.8)
        assert not Path(f"{marker}.late").exists(), "cancelled process child kept running"
        assert RunLog.records(run.log) == records
        active = next(r for r in records if r.get("node") == "_active_process")
        assert active["status"] == "cancelled"
        assert records[-1]["record"] == "run_end"
        assert records[-1]["status"] == "cancelled"
        assert [r["seq"] for r in records] == list(range(1, len(records) + 1))
    finally:
        stop.set()
        thread.join(3)
        flow.close_owned_pool()
    assert not thread.is_alive()


def test_process_worker_crash_fails_run_and_returns(tmp_path):
    @node
    def campaign():
        return _kills_its_worker(1)

    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        graph = construct_node(flow, campaign)
        with pytest.raises((ChildProcessError, OSError, RuntimeError, pickle.PicklingError)):
            flow.run(graph)
    recs = _read_log(tmp_path)
    assert recs[-1]["record"] == "run_end"
    assert recs[-1]["status"] == "error"


def test_submit_and_run_inside_process_worker_are_rejected(tmp_path):
    @node
    def root():
        return _submits_inside()

    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        with pytest.raises(RuntimeError, match="process worker"):
            flow.run(construct_node(flow, root))

    with FlowExecutor(process_workers=1, log=None) as flow:
        with pytest.raises(RuntimeError, match="process worker"):
            flow.run(construct_node(flow, _parent_of_calls, 2))


@node(retries=0)
def _returns_a_live_future():
    import concurrent.futures

    return concurrent.futures.Future()


def test_process_node_with_dependency_runs_in_child_and_logs_dependency(tmp_path):
    @node
    def campaign():
        first = _plain(4)
        return _plain(first)

    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        run = flow.run(construct_node(flow, campaign))
    assert run.result == 16
    nodes = [r for r in _node_records(_read_log(tmp_path)) if r["node"] == "_plain"]
    assert [n["status"] for n in nodes] == ["ok", "ok"]
    second = next(n for n in nodes if n["dependencies"])
    assert second["dependencies"] == [
        {"node": "_plain", "path": ["campaign", "_plain"], "instance": 1}
    ]


def test_process_worker_returning_a_live_future_fails(tmp_path):
    @node
    def campaign():
        return _returns_a_live_future()

    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        with pytest.raises(RuntimeError, match="cannot return a live future"):
            flow.run(construct_node(flow, campaign))
    record = next(
        r for r in _node_records(_read_log(tmp_path)) if r["node"] == "_returns_a_live_future"
    )
    assert record["status"] == "error"
    assert record["error"]["type"] == "RuntimeError"


def test_process_dispatch_failure_is_logged_as_skipped_dispatch_failed(tmp_path, monkeypatch):
    @node
    def campaign():
        return _plain(1)

    original = RecursivePool.submit

    def failing_submit(pool, graph_future, *, force=False):
        if graph_future.name == "campaign":
            raise RuntimeError("process dispatch broke")
        return original(pool, graph_future, force=force)

    monkeypatch.setattr(RecursivePool, "submit", failing_submit)
    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        with pytest.raises(RuntimeError, match="process dispatch broke"):
            flow.run(construct_node(flow, campaign))
    records = _read_log(tmp_path)
    nodes = _node_records(records)
    campaign = next(r for r in nodes if r["node"] == "campaign")
    assert campaign["status"] == "skipped"
    assert campaign["reason"] == "dispatch failed"
    assert campaign["error"] == {
        "type": "RuntimeError",
        "message": "process dispatch broke",
    }
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "error"
    assert records[-1]["error"] == {
        "type": "RuntimeError",
        "message": "process dispatch broke",
    }
