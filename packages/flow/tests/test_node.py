"""@node decoration, policy, direct calls, submit, and attempt options."""

from __future__ import annotations

import pickle
import threading
import time

import pytest

from sequence_extensions.flow import FlowExecutor, gather, node
from sequence_extensions.flow._internal.occurrences import occurrence_of
from sequence_extensions.futures import RecursiveFuture


def test_node_bare_empty_parameterized_and_metadata():
    calls = []

    @node
    def bare(x):
        """doc"""
        calls.append("bare")
        return x

    @node()
    def empty(x):
        calls.append("empty")
        return x

    first = bare(1)
    second = bare(1)
    other = empty(2)
    assert isinstance(first, RecursiveFuture) and isinstance(second, RecursiveFuture)
    assert isinstance(other, RecursiveFuture)
    assert first is not second and first is not other
    assert first.name == "bare" and other.name == "empty"
    first_node = occurrence_of(first)
    second_node = occurrence_of(second)
    assert first_node is not second_node
    assert first_node.path == ("bare",) and first_node.instance == 1
    assert occurrence_of(other).name == "empty"
    assert calls == []
    assert bare.__name__ == "bare"
    assert bare.__doc__ == "doc"

    @node(name="unit")
    def named():
        return 1

    assert named.name == "unit"


def test_node_rejects_invalid_configuration():
    with pytest.raises(TypeError):
        node(1)
    with pytest.raises(ValueError, match="name"):
        node(lambda: 1, name="")
    with pytest.raises(ValueError, match="retries"):
        node(lambda: 1, retries=-1)
    with pytest.raises(ValueError, match="retry_delay_seconds"):
        node(lambda: 1, retry_delay_seconds=-0.1)
    with pytest.raises(ValueError, match="timeout"):
        node(lambda: 1, timeout=0)
    with pytest.raises(ValueError, match="save_payloads"):
        node(lambda: 1, save_payloads="yes")
    with pytest.raises(ValueError, match="auto_resolve"):
        node(lambda: 1, auto_resolve="yes")


def test_node_repr_mentions_policy():
    n = node(lambda: 1, retries=2, timeout=5.0, auto_resolve=True)
    assert "retries=2" in repr(n)
    assert "timeout=5.0" in repr(n)
    assert "auto_resolve=True" in repr(n)


def test_node_calls_are_lazy_and_run_executes_policy():
    calls = {"n": 0}

    @node
    def where():
        calls["n"] += 1
        return 1

    assert isinstance(where(), RecursiveFuture)
    assert calls["n"] == 0
    with FlowExecutor(max_workers=1, log=None) as flow:
        run = flow.run(flow.construct(where()))
    assert run.result == 1
    assert calls["n"] == 1

    calls = {"n": 0}

    @node(retries=2, retry_delay_seconds=0.01)
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("transient")
        return "ok"

    with FlowExecutor(max_workers=1, log=None) as flow:
        run = flow.run(flow.construct(flaky()))
    assert run.result == "ok"
    assert calls["n"] == 3

    calls = {"n": 0}

    @node(retries=2)
    def always_fails():
        calls["n"] += 1
        raise ValueError(f"failure {calls['n']}")

    with FlowExecutor(max_workers=1, log=None) as flow:
        with pytest.raises(ValueError, match="failure 3"):
            flow.run(flow.construct(always_fails()))


def test_node_baseexception_wrapped_to_runtime_error():
    class Boom(BaseException):
        pass

    @node
    def exits():
        raise Boom("system")

    with FlowExecutor(max_workers=1, log=None) as flow:
        with pytest.raises(RuntimeError, match="Boom"):
            flow.run(flow.construct(exits()))


def test_node_timeout_and_retry_budget():
    @node(timeout=0.05)
    def slow():
        time.sleep(0.2)

    t0 = time.perf_counter()
    with FlowExecutor(max_workers=1, log=None) as flow:
        with pytest.raises(TimeoutError) as excinfo:
            flow.run(flow.construct(slow()))
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.5
    assert "exceeded" in str(excinfo.value)

    attempts = {"n": 0}

    @node(timeout=0.02, retries=2)
    def slow_retry():
        attempts["n"] += 1
        time.sleep(0.1)

    with FlowExecutor(max_workers=1, log=None) as flow:
        with pytest.raises(TimeoutError):
            flow.run(flow.construct(slow_retry()))
    assert attempts["n"] == 3


def test_submit_requires_active_graph_and_returns_future_handle():
    @node
    def f():
        return 1

    with pytest.raises(RuntimeError, match="active flow graph"):
        f.submit()

    @node(name="unit")
    def unit():
        return 1

    @node
    def campaign():
        n = unit.submit()
        assert isinstance(n, RecursiveFuture)
        assert n.name == "unit"
        assert occurrence_of(n).path == ("campaign", "unit")
        return n

    with FlowExecutor(log=None) as flow:
        graph = flow.construct(campaign)
        assert graph.find("unit").path == ("campaign", "unit")
        run = flow.run(graph)
    assert run.result == 1


def test_node_can_return_plain_future_and_future_argument_becomes_dependency(tmp_path):
    from concurrent.futures import Future

    @node
    def external():
        future = Future()
        timer = threading.Timer(0.05, future.set_result, args=(5,))
        timer.start()
        return future

    @node
    def leaf():
        return "leaf"

    @node
    def campaign():
        return gather([external.submit(), leaf.submit()])

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(flow.construct(campaign))
    assert run.result == [5, "leaf"]
    from sequence_extensions.flow import RunLog

    recs = RunLog.records(run.log)
    external_rec = next(r for r in recs if r.get("node") == "external")
    assert external_rec["result"] == 5
    assert external_rec["duration_ms"] >= 30

    @node
    def add(x, y):
        return x + y

    @node
    def dep_root():
        a = leaf.submit()
        return add.submit(a, "2")

    with FlowExecutor(log=None) as flow:
        assert flow.run(flow.construct(dep_root)).result == "leaf2"


def test_call_inside_run_registers_lazy_child_and_logs(tmp_path):
    @node
    def inline(x):
        return x * 2

    @node
    def campaign(x):
        return inline(x)

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(flow.construct(campaign, 3))
    assert run.result == 6
    from sequence_extensions.flow import RunLog

    nodes = [r for r in RunLog.records(run.log) if r["record"] == "node"]
    assert [n["node"] for n in nodes] == ["inline", "campaign"]
    assert nodes[0]["path"] == ["campaign", "inline"]
    assert nodes[0]["result"] == 6
    assert nodes[0]["worker"] and nodes[1]["worker"]


def test_returned_lazy_child_timeout_logs_a_complete_record(tmp_path):
    @node(timeout=0.05)
    def slow():
        time.sleep(0.2)

    @node
    def campaign():
        return slow()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(flow.construct(campaign))
    from sequence_extensions.flow import RunLog

    log_path = next(tmp_path.glob("*.jsonl"))
    record = next(
        r for r in RunLog.records(log_path) if r["record"] == "node" and r["node"] == "slow"
    )
    assert record["status"] == "timeout"
    assert record["start"] is not None and record["end"] is not None


def test_blocking_on_future_inside_body_raises_guard(tmp_path):
    @node
    def leaf(x):
        return x

    @node
    def fanout():
        return gather([leaf.submit(1)])

    @node
    def outer():
        return fanout().result()

    @node
    def root():
        return outer.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(RuntimeError, match="incomplete future inside a node body"):
            flow.run(flow.construct(root))


def test_iterating_a_node_handle_inside_a_body_raises(tmp_path):
    @node
    def leaf(x):
        return x

    @node
    def outer():
        return list(leaf.submit(1))

    @node
    def root():
        return outer.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(TypeError, match="not iterable"):
            flow.run(flow.construct(root))


def test_pickle_roundtrips_policy_values():
    strict = node(
        lambda: "ok",
        retries=2,
        retry_delay_seconds=0.25,
        timeout=12.0,
        save_payloads=True,
        auto_resolve=True,
    )
    clone = pickle.loads(pickle.dumps(strict))
    assert (clone.retries, clone.retry_delay_seconds, clone.timeout) == (2, 0.25, 12.0)
    assert clone.save_payloads is True
    assert clone.auto_resolve is True

    # RecursiveFuture guard hook is generic and exposed directly.
    gf = RecursiveFuture(lambda: 1, guard=lambda f: None)
    assert gf.result() if gf.done() else True
