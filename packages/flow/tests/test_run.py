"""FlowExecutor.run: identity, log contents, drain, failures, policy, pool."""

from __future__ import annotations

import concurrent.futures
import threading
import time
from pathlib import Path

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, Run, RunLog, gather, node
from sequence_extensions.futures import CycleError, RecursivePool


def _read_log(log_dir):
    return RunLog.records(next(Path(log_dir).glob("*.jsonl")))


def _node_records(recs):
    return [r for r in recs if r["record"] == "node"]


def test_run_writes_start_node_end_and_graph_records(tmp_path):
    @node
    def campaign():
        return 42

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, campaign)
        run = flow.run(graph)

    assert isinstance(run, Run)
    assert run.result == 42 and run.status == "ok"
    recs = _read_log(tmp_path)
    assert recs[0]["record"] == "run_start"
    assert recs[-1]["record"] == "run_end"
    assert recs[0]["node"] == "campaign"
    assert recs[-1]["status"] == "ok" and recs[-1]["result"] == 42
    assert recs[0]["run_id"] == recs[-1]["run_id"] == run.run_id
    assert graph.records == recs
    assert run.log == next(Path(tmp_path).glob("*.jsonl"))


def test_run_id_name_default_log_and_disabled_log(monkeypatch, tmp_path):
    @node
    def campaign():
        return 1

    with FlowExecutor(log=None, name="camp") as flow:
        a = flow.run(construct_node(flow, campaign))
        b = flow.run(construct_node(flow, campaign))
    assert a.run_id != b.run_id and a.run_id.startswith("camp-")
    assert a.log is None and a.result == 1 and a.error is None
    assert a.run_id in a.run_id

    monkeypatch.chdir(tmp_path)
    with FlowExecutor() as flow:
        c = flow.run(construct_node(flow, campaign))
    assert (tmp_path / "runs").exists()
    assert c.log.parent == Path("runs")

    with pytest.raises(ValueError, match="log"):
        FlowExecutor(log=123)


def test_run_args_and_large_result_stay_complete(tmp_path):
    case = tmp_path / "case.csv"
    case.write_text("value\n10\n")

    @node
    def campaign(path, tolerance=0.5):
        return str(path)

    with FlowExecutor(log=tmp_path) as flow:
        flow.run(construct_node(flow, campaign, case, tolerance=0.25))
    start = _read_log(tmp_path)[0]
    assert start["args"][0]["path"] == str(case)
    assert start["args"][0]["sha256"] is not None
    assert start["kwargs"] == {"tolerance": 0.25}

    @node
    def bulky():
        return list(range(50))

    with FlowExecutor(log=tmp_path / "complete") as flow:
        flow.run(construct_node(flow, bulky))
    records = _read_log(tmp_path / "complete")
    assert records[-1]["result"] == list(range(50))
    assert _node_records(records)[0]["result"] == list(range(50))


def test_run_awaits_gathered_children(tmp_path):
    done = []

    @node
    def sleeper(i):
        time.sleep(0.05)
        done.append(i)
        return i

    @node
    def campaign():
        return gather([sleeper(i) for i in range(4)])

    with FlowExecutor(log=tmp_path, max_workers=4) as flow:
        run = flow.run(construct_node(flow, campaign))
    assert run.result == [0, 1, 2, 3]
    assert sorted(done) == [0, 1, 2, 3]


def test_error_is_recorded_and_reraised_with_run(tmp_path):
    @node
    def campaign():
        raise ValueError("campaign failed")

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(ValueError, match="campaign failed") as excinfo:
            flow.run(construct_node(flow, campaign))
    run = excinfo.value.run
    assert run.status == "error" and isinstance(run.error, ValueError)
    recs = _read_log(tmp_path)
    assert recs[-1]["record"] == "run_end" and recs[-1]["status"] == "error"
    assert recs[-1]["error"] == {"type": "ValueError", "message": "campaign failed"}


def test_failed_dependency_skips_dependent_with_cause(tmp_path):
    @node
    def boom():
        raise ValueError("upstream failed")

    @node
    def downstream(x):
        return x

    @node
    def campaign():
        a = boom()
        return downstream(a)

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(ValueError, match="upstream failed"):
            flow.run(construct_node(flow, campaign))
    recs = _read_log(tmp_path)
    by_name = {}
    for rec in _node_records(recs):
        by_name.setdefault(rec["node"], []).append(rec)
    assert [r["status"] for r in by_name["boom"]] == ["error"]
    assert [r["status"] for r in by_name["downstream"]] == ["skipped"]
    skipped = by_name["downstream"][0]
    assert skipped["attempt"] == 0
    assert skipped["reason"] == "dependency failed"
    assert skipped["error"]["type"] == "ValueError"
    assert skipped["path"] == ["campaign", "downstream"]


def test_failure_skips_reachable_dependent_on_owned_pool(tmp_path):
    @node
    def boom():
        raise RuntimeError("abort")

    @node
    def downstream(x):
        return x

    @node
    def campaign():
        return gather([boom(), downstream(boom())])

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(RuntimeError, match="abort"):
            flow.run(construct_node(flow, campaign))
    recs = _read_log(tmp_path)
    tasks = _node_records(recs)
    skipped = [r for r in tasks if r["status"] == "skipped"]
    assert skipped and all(r["reason"] == "dependency failed" for r in skipped)
    assert recs[-1]["status"] == "error"


@pytest.mark.parametrize("max_workers", [1, 2, 3])
def test_max_workers_bounds_concurrency(max_workers):
    tasks = max_workers * 2
    barrier = threading.Barrier(max_workers, timeout=5)
    lock = threading.Lock()
    in_flight = 0
    peak = 0

    @node
    def work(i):
        nonlocal in_flight, peak
        with lock:
            in_flight += 1
            peak = max(peak, in_flight)
        try:
            barrier.wait()
        finally:
            with lock:
                in_flight -= 1
        return i

    @node
    def campaign():
        return gather([work(i) for i in range(tasks)])

    with FlowExecutor(max_workers=max_workers, log=None) as flow:
        run = flow.run(construct_node(flow, campaign))
    assert sorted(run.result) == list(range(tasks))
    assert peak == max_workers and in_flight == 0


def test_node_policy_records_values_and_sources(tmp_path):
    @node(retries=2, retry_delay_seconds=0.0, timeout=5.0)
    def flaky():
        return 1

    @node
    def campaign():
        return flaky()

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, campaign)
        flow.override(graph, graph.find("flaky"), policy={"timeout": 1.0})
        run = flow.run(graph)
        assert run.status == "ok"
    recs = [r for r in _node_records(_read_log(tmp_path)) if r["node"] == "flaky"]
    assert recs[0]["policy"] == {
        "retries": 2,
        "retry_delay_seconds": 0.0,
        "timeout": 1.0,
        "save_payloads": False,
        "source": {
            "retries": "node",
            "retry_delay_seconds": "node",
            "timeout": "code",
            "save_payloads": "builtin",
        },
    }

    @node
    def plain():
        return 2

    @node
    def root():
        return plain()

    with FlowExecutor(log=tmp_path / "plan") as flow:
        graph = construct_node(flow, root)
        plan = flow.export_plan(graph)
        plan["overrides"].append(
            {
                "name": "plain",
                "path": ["root", "plain"],
                "instance": 1,
                "policy": {"timeout": 1.0},
            }
        )
        loaded = construct_node(flow, root, plan=plan)
        flow.run(loaded)
    rec = next(r for r in _node_records(_read_log(tmp_path / "plan")) if r["node"] == "plain")
    assert rec["policy"]["timeout"] == 1.0
    assert rec["policy"]["source"]["timeout"] == "plan"


def test_dependencies_instances_and_skips_keep_identity(tmp_path):
    @node
    def make(value):
        return value

    @node
    def join(values):
        return values

    @node
    def campaign():
        made = [make(1), make(2)]
        return join(gather(made))

    with FlowExecutor(log=tmp_path) as flow:
        flow.run(construct_node(flow, campaign))
    records = _node_records(_read_log(tmp_path))
    made = [r for r in records if r["node"] == "make"]
    joined = next(r for r in records if r["node"] == "join")
    assert [r["instance"] for r in made] == [1, 2]
    assert joined["dependencies"] == [
        {"node": "make", "path": ["campaign", "make"], "instance": 1},
        {"node": "make", "path": ["campaign", "make"], "instance": 2},
    ]

    @node
    def boom():
        raise RuntimeError("upstream failed")

    @node
    def child(value):
        return value

    @node
    def failing():
        return child(boom())

    with FlowExecutor(log=tmp_path / "failing") as flow:
        with pytest.raises(RuntimeError, match="upstream failed"):
            flow.run(construct_node(flow, failing))
    skipped = next(
        r
        for r in _node_records(_read_log(tmp_path / "failing"))
        if r["node"] == "child" and r["status"] == "skipped"
    )
    assert skipped["instance"] == 1
    assert skipped["dependencies"] == [{"node": "boom", "path": ["failing", "boom"], "instance": 1}]
    assert "policy" not in skipped


def test_nested_nodes_share_one_log_and_paths(tmp_path):
    @node
    def leaf(x):
        return x + 1

    @node
    def middle():
        return leaf(1)

    @node
    def outer():
        return middle()

    with FlowExecutor(log=tmp_path) as flow:
        run = flow.run(construct_node(flow, outer))
    assert run.result == 2
    assert [p.name for p in tmp_path.glob("*.jsonl")] == [run.log.name]
    records = _node_records(_read_log(tmp_path))
    leaf_record = next(r for r in records if r["node"] == "leaf")
    assert leaf_record["path"] == ["outer", "middle", "leaf"]
    assert leaf_record["parent_attempt"] == 1
    assert {r["node"] for r in records} == {"outer", "middle", "leaf"}


def test_run_inside_a_node_is_rejected(tmp_path):
    @node
    def child():
        return 1

    @node
    def parent():
        with FlowExecutor(log=None) as flow:
            return flow.run(construct_node(flow, child)).result

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(RuntimeError, match="top-level"):
            flow.run(construct_node(flow, parent))


def test_timeout_records_timeout_and_attempt_number(tmp_path):
    @node(timeout=0.05)
    def slow():
        time.sleep(0.5)

    @node
    def campaign():
        return slow()

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(construct_node(flow, campaign))
    nodes = _node_records(_read_log(tmp_path))
    slow_rec = next(r for r in nodes if r["node"] == "slow")
    assert slow_rec["status"] == "timeout" and slow_rec["attempt"] == 1
    assert slow_rec["error"]["type"] == "TimeoutError"
    assert slow_rec["policy"]["timeout"] == 0.05


def test_caller_owned_pool_is_reused_not_closed():
    @node
    def leaf(x):
        return x * 2

    @node
    def campaign():
        return gather([leaf(i) for i in range(3)])

    shared = RecursivePool(max_workers=2)
    try:
        with FlowExecutor(pool=shared, log=None) as flow:
            run = flow.run(construct_node(flow, campaign))
        assert run.result == [0, 2, 4]
        from sequence_extensions.futures import RecursiveFuture

        assert shared.result(RecursiveFuture(lambda: 1), timeout=5) == 1
        with FlowExecutor(pool=shared, log=None) as flow:
            run2 = flow.run(construct_node(flow, campaign))
        assert run2.result == [0, 2, 4]
    finally:
        shared.close()


def test_none_root_result_is_success():
    @node
    def campaign():
        return None

    with FlowExecutor(log=None) as flow:
        run = flow.run(construct_node(flow, campaign))
    assert run.status == "ok"
    assert run.result is None and run.error is None


def test_closed_supplied_pool_is_an_error_not_rootless_success(tmp_path, monkeypatch):
    pool = RecursivePool(max_workers=1)
    pool.close()
    stop = threading.Event()
    original_submit = pool.submit

    def submit_then_stop(root_future):
        evaluation = original_submit(root_future)
        stop.set()
        return evaluation

    monkeypatch.setattr(pool, "submit", submit_then_stop)

    @node
    def campaign():
        return 1

    with FlowExecutor(pool=pool, log=tmp_path) as flow:
        graph = construct_node(flow, campaign)
        with pytest.raises(concurrent.futures.CancelledError) as excinfo:
            flow.run(graph, cancel=stop)
    run = excinfo.value.run
    assert run.status == "error" and run.result is None
    records = RunLog.records(run.log)
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "error"


def test_rootless_evaluation_is_an_error_not_success(monkeypatch):
    class RootlessEvaluation:
        @staticmethod
        def result():
            return None

        @staticmethod
        def done():
            return True

        @staticmethod
        def cancel():
            return False

    monkeypatch.setattr(RecursivePool, "submit", lambda *args, **kwargs: RootlessEvaluation())

    @node
    def campaign():
        return None

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign)
        with pytest.raises(RuntimeError, match="without a resolved root result") as excinfo:
            flow.run(graph)
    assert excinfo.value.run.status == "error"


def test_returned_work_cycle_preserves_verdict_and_complete_records(tmp_path):
    handles = {}

    @node
    def child():
        return handles["root"]

    @node
    def root():
        return child()

    handle = root()
    handles["root"] = handle
    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        graph = flow.construct(handle, expand=True)
        with pytest.raises(CycleError) as excinfo:
            flow.run(graph)

    error = excinfo.value
    assert type(error) is CycleError
    run = error.run
    assert run.status == "error" and run.result is None
    assert run.error is error
    records = graph.records
    assert records == RunLog.records(run.log)
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "error"
    assert records[-1]["error"]["type"] == "CycleError"
    logical = [record for record in records if record["record"] == "node"]
    assert {(record["node"], record["status"], record["reason"]) for record in logical} == {
        ("root", "skipped", "pending at run end"),
        ("child", "skipped", "pending at run end"),
    }


def test_fixed_clock_pins_identity_timing_order_and_bytes(tmp_path):
    @node
    def leaf(x):
        return x * 2

    @node
    def campaign():
        return gather([leaf(i) for i in range(4)])

    def run_once():
        with FlowExecutor(log=tmp_path, max_workers=4, fixed_clock=True) as flow:
            run = flow.run(construct_node(flow, campaign))
        return (tmp_path / "campaign-fixed.jsonl").read_bytes(), run

    first, run = run_once()
    records = RunLog.records(tmp_path / "campaign-fixed.jsonl")
    assert [r["record"] for r in records] == ["run_start"] + ["node"] * 5 + ["run_end"]
    assert all(r.get("worker") == "fixed" for r in records if r["record"] == "node")
    assert all(r.get("duration_ms") == 0 for r in records if "duration_ms" in r)
    assert run.run_id == "campaign-fixed"
    second, _ = run_once()
    assert first == second


def test_run_clears_provisional_values_and_recomputes(tmp_path):
    calls = []

    @node
    def leaf(x):
        calls.append(x)
        return x

    @node
    def campaign():
        return gather([leaf(1)])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign)
        flow.enable_auto_resolve(graph, graph.find("leaf"))
        snapshot = flow.resolve(graph)
        assert graph.find("leaf") in snapshot
        calls.clear()
        run = flow.run(graph)
        assert run.result == [1]
        assert calls == [1]
        assert graph.has_unresolved_nodes is False


def test_fixed_clock_rejects_concurrent_same_path(tmp_path):
    gate = threading.Event()
    started = threading.Event()

    @node
    def leaf():
        started.set()
        gate.wait(5)
        return 1

    @node
    def root():
        return leaf()

    errors = []

    def first():
        try:
            with FlowExecutor(log=tmp_path, fixed_clock=True, name="same") as flow:
                flow.run(construct_node(flow, root))
        except BaseException as exc:
            errors.append(exc)

    t = threading.Thread(target=first)
    t.start()
    assert started.wait(2)
    with FlowExecutor(log=tmp_path, fixed_clock=True, name="same") as flow:
        with pytest.raises(RuntimeError, match="already open"):
            flow.run(construct_node(flow, root))
    gate.set()
    t.join(5)
    assert not errors


def test_dynamic_submission_during_body_runs_when_returned(tmp_path):
    gated_started = threading.Event()
    late_gate = threading.Event()
    late_submitted = threading.Event()
    late_done = threading.Event()

    @node
    def late():
        late_done.set()
        return 99

    @node
    def gated():
        gated_started.set()
        assert late_gate.wait(5)
        handle = late()
        late_submitted.set()
        return handle

    @node
    def root():
        return gated()

    result = {}

    def target():
        with FlowExecutor(max_workers=2, log=tmp_path) as flow:
            result["run"] = flow.run(construct_node(flow, root))

    thread = threading.Thread(target=target)
    thread.start()
    try:
        assert gated_started.wait(2)
        late_gate.set()
        assert late_submitted.wait(2)
    finally:
        late_gate.set()
        thread.join(3)
    assert not thread.is_alive()
    run = result["run"]
    assert run.status == "ok" and run.result == 99
    assert late_done.is_set()
    records = _read_log(tmp_path)
    statuses = {r["node"]: r["status"] for r in _node_records(records)}
    assert statuses == {"root": "ok", "gated": "ok", "late": "ok"}
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "ok"


def test_caller_owned_pool_is_usable_after_failed_run(tmp_path):
    @node
    def fine():
        return 3

    @node
    def campaign():
        raise ValueError("root failed")

    shared = RecursivePool(max_workers=2)
    try:
        with FlowExecutor(pool=shared, log=tmp_path) as flow:
            with pytest.raises(ValueError, match="root failed"):
                flow.run(construct_node(flow, campaign))
        from sequence_extensions.futures import RecursiveFuture

        assert shared.result(RecursiveFuture(lambda: 7), timeout=5) == 7
        with FlowExecutor(pool=shared, log=None) as flow:
            run = flow.run(construct_node(flow, fine))
        assert run.result == 3
    finally:
        shared.close()
    records = _read_log(tmp_path)
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "error"
    assert records[-1]["error"] == {"type": "ValueError", "message": "root failed"}
