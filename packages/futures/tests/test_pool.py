"""Pool-surface behavior: evaluation, reuse, force, cancellation, rejection."""

import concurrent.futures
import threading

import pytest

from sequence_extensions.futures import (
    BusyStepError,
    CycleError,
    RecursiveFuture,
    RecursiveGraph,
    RecursivePool,
    snapshot,
)


def test_evaluate_dependency_graph_dependency_order_and_shared_once():
    # CP-066
    calls = []

    def make(label, value):
        calls.append(label)
        return value

    shared = RecursiveFuture(make, "shared", 4).set_name("shared")
    left = RecursiveFuture(lambda x: x + 1, shared).set_name("left")
    right = RecursiveFuture(lambda x: x * 2, shared).set_name("right")
    root = RecursiveFuture(lambda a, b: a + b, left, right).set_name("root")
    with RecursivePool(2) as pool:
        assert pool.result(root) == (5 + 8)
    assert calls == ["shared"]


def test_bound_concurrency():
    # CP-066
    active = 0
    peak = 0
    lock = threading.Lock()
    gate = threading.Event()

    def worker():
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        gate.wait(0.15)
        with lock:
            active -= 1
        return 1

    nodes = [RecursiveFuture(worker) for _ in range(4)]
    root = RecursiveFuture(lambda *values: sum(values), *nodes)
    with RecursivePool(2) as pool:
        assert pool.result(root) == 4
    assert peak <= 2


def test_returned_work_resolves_to_final_value_and_shape_records_edge():
    # CP-066, CP-088
    inner = RecursiveFuture(lambda: 3).set_name("inner")
    outer = RecursiveFuture(lambda: inner).set_name("outer")
    with RecursivePool(2) as pool:
        assert pool.result(outer) == 3
    assert any(edge.kind == "returned" for edge in snapshot(outer).edges)


def test_returned_work_cycle_fails_during_evaluation():
    # CP-066, CP-098
    holder = []
    a = RecursiveFuture(lambda: holder[0])
    b = RecursiveFuture(lambda: holder[1])
    holder.extend([a, b])
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError):
            pool.result(a, timeout=2)


def test_failure_propagates_unchanged_cancels_dependents_only():
    # CP-076, CP-105
    error = ValueError("failure")
    release = threading.Event()
    side_effect = []

    def bad():
        raise error

    def independent():
        release.wait(2)
        side_effect.append("ran")
        return "ok"

    failed = RecursiveFuture(bad).set_name("failed")
    dependent = RecursiveFuture(lambda x: x, failed).set_name("dependent")
    other = RecursiveFuture(independent).set_name("other")
    root = RecursiveFuture(lambda a, b: (a, b), dependent, other).set_name("root")
    with RecursivePool(3) as pool:
        evaluation = pool.submit(root)
        with pytest.raises(ValueError) as raised:
            failed.result(timeout=2)
        assert raised.value is error
        release.set()
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=2)
    assert dependent.cancelled()
    origin = RecursiveGraph(dependent).failure_origin(dependent)
    assert origin is not None and origin.step is failed and origin.error is error
    assert other.result(timeout=2) == "ok"
    assert side_effect == ["ran"]


def test_root_failure_reaches_caller_unchanged():
    # CP-076
    error = RuntimeError("boom")

    def bad():
        raise error

    node = RecursiveFuture(bad)
    with RecursivePool(2) as pool:
        with pytest.raises(RuntimeError) as raised:
            pool.result(node, timeout=2)
    assert raised.value is error


def test_reuse_and_selective_rerun_after_override():
    # CP-092
    calls = []

    def make(label, value):
        calls.append(label)
        return value

    a = RecursiveFuture(make, "a", 1).set_name("a")
    b = RecursiveFuture(make, "b", 2).set_name("b")
    root = RecursiveFuture(lambda x, y: x + y, a, b).set_name("root")
    with RecursivePool(2) as pool:
        assert pool.result(root) == 3
        assert calls == ["a", "b"]
        assert pool.result(root) == 3
        assert calls == ["a", "b"]
        a.override_arguments("a", 10)
        assert pool.result(root) == 12
    assert calls == ["a", "b", "a"]


def test_force_reruns_full_chain_once_per_shared_step():
    # CP-104
    calls = []

    def make(label, value):
        calls.append(label)
        return value

    shared = RecursiveFuture(make, "shared", 1)
    left = RecursiveFuture(lambda x: calls.append("left") or x + 1, shared)
    right = RecursiveFuture(lambda x: calls.append("right") or x + 2, shared)
    root = RecursiveFuture(lambda a, b: calls.append("root") or a + b, left, right)
    with RecursivePool(2) as pool:
        assert pool.result(root) == 5
        calls.clear()
        assert pool.result(root, force=True) == 5
    assert sorted(calls) == ["left", "right", "root", "shared"]
    assert calls.count("shared") == 1


def test_evaluation_cancel_stops_pending_and_leaves_running_work():
    # CP-097
    gate = threading.Event()
    started = threading.Event()
    ran_root = []

    def slow():
        started.set()
        gate.wait(3)
        return "slow"

    slow_node = RecursiveFuture(slow).set_name("slow")
    root = RecursiveFuture(lambda x: ran_root.append(x), slow_node).set_name("root")
    with RecursivePool(2) as pool:
        evaluation = pool.submit(root)
        assert started.wait(1)
        assert evaluation.cancel() is True
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=1)
        assert not root.done()
        gate.set()
        assert slow_node.result(timeout=2) == "slow"
    assert ran_root == []


def test_busy_step_rejects_second_pool_evaluation_when_reached():
    # CP-066
    gate = threading.Event()
    started = threading.Event()

    def slow():
        started.set()
        gate.wait(3)
        return 1

    node = RecursiveFuture(slow).set_name("busy")
    with RecursivePool(2) as pool:
        first = pool.submit(node)
        assert started.wait(1)
        second = pool.submit(node)
        with pytest.raises(BusyStepError):
            second.result(timeout=1)
        gate.set()
        assert first.result(timeout=2) == 1


def test_busy_rejection_keeps_settled_results_and_cancels_pending():
    # CP-066
    fast_calls = []

    def fast():
        fast_calls.append(1)
        return "fast"

    gate = threading.Event()
    started = threading.Event()

    def slow():
        started.set()
        gate.wait(3)
        return "slow"

    fast_node = RecursiveFuture(fast).set_name("fast")
    assert fast_node.run() == "fast"
    busy = RecursiveFuture(slow).set_name("busy")
    root = RecursiveFuture(lambda a, b: (a, b), fast_node, busy).set_name("root")
    with RecursivePool(2) as pool:
        first = pool.submit(busy)
        assert started.wait(1)
        second = pool.submit(root)
        with pytest.raises(BusyStepError):
            second.result(timeout=1)
        assert fast_node.done() and fast_node.result() == "fast"
        assert not root.done()
        gate.set()
        assert first.result(timeout=2) == "slow"
    assert fast_calls == [1]


def test_direct_run_is_not_claimed_by_pool_evaluation():
    # CP-066
    gate = threading.Event()
    started = threading.Event()
    calls = 0
    lock = threading.Lock()

    def slow():
        nonlocal calls
        with lock:
            calls += 1
            call = calls
        if call == 1:
            started.set()
            gate.wait(2)
            return 1
        return 2

    node = RecursiveFuture(slow).set_name("node")
    with RecursivePool(2) as pool:
        evaluation = pool.submit(node)
        assert started.wait(1)
        assert node.run() == 2
        gate.set()
        assert evaluation.result(timeout=2) == 1


def test_plain_future_dependency_is_resolved():
    # CP-066
    external = concurrent.futures.Future()
    node = RecursiveFuture(lambda value: value + 1, external)
    with RecursivePool(2) as pool:
        evaluation = pool.submit(node)
        external.set_result(41)
        assert evaluation.result(timeout=2) == 42


def test_plain_future_dependency_failure_cancels_dependent():
    # CP-076
    external = concurrent.futures.Future()
    node = RecursiveFuture(lambda value: value, external)
    with RecursivePool(2) as pool:
        evaluation = pool.submit(node)
        external.set_exception(ValueError("external"))
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=2)
    assert node.cancelled()


def test_pool_close_and_context_lifecycle():
    # CP-066
    gate = threading.Event()
    started = threading.Event()

    def slow():
        started.set()
        gate.wait(0.2)
        return 1

    node = RecursiveFuture(slow)
    pool = RecursivePool(1)
    evaluation = pool.submit(node)
    assert started.wait(1)
    pool.close()
    assert evaluation.done()
    assert evaluation.cancelled()
    with pytest.raises(RuntimeError):
        pool.__enter__()


def test_closed_pool_submit_returns_cancelled_evaluation():
    with RecursivePool(1) as pool:
        pass
    node = RecursiveFuture(lambda: 1)
    evaluation = pool.submit(node)
    with pytest.raises(concurrent.futures.CancelledError):
        evaluation.result(timeout=1)
