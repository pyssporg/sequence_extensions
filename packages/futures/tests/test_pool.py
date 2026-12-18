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
    validate,
)


class _RaisingPlainFuture(concurrent.futures.Future):
    def add_done_callback(self, fn, *args, **kwargs):
        raise RuntimeError("callback registration failed")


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


def test_busy_rejection_cleans_pending_keeps_settled_and_releases_claims():
    # CP-066
    first_started = threading.Event()
    first_release = threading.Event()

    def busy_body():
        first_started.set()
        first_release.wait(5)
        return "busy"

    busy = RecursiveFuture(busy_body).set_name("busy")
    settled_calls = []
    settled = RecursiveFuture(lambda: settled_calls.append(1) or "settled").set_name("settled")
    assert settled.run() == "settled"
    running_started = threading.Event()
    running_release = threading.Event()
    running_calls = []

    def running_body():
        running_calls.append(1)
        running_started.set()
        running_release.wait(5)
        return "running"

    running_node = RecursiveFuture(running_body).set_name("running")
    queued_calls = []

    def queued_body():
        queued_calls.append(1)
        return "queued"

    queued = RecursiveFuture(queued_body).set_name("queued")
    returns_ready = threading.Event()
    returns_release = threading.Event()

    def returns_busy():
        returns_ready.set()
        returns_release.wait(5)
        return busy

    returns = RecursiveFuture(returns_busy).set_name("returns")
    root = RecursiveFuture(
        lambda a, b, c, d: (a, b, c, d), settled, running_node, returns, queued
    ).set_name("root")
    with RecursivePool(1) as holder_pool, RecursivePool(2) as pool:
        try:
            first = holder_pool.submit(busy)
            assert first_started.wait(2)
            second = pool.submit(root)
            assert running_started.wait(2)
            assert returns_ready.wait(2)
            returns_release.set()
            with pytest.raises(BusyStepError):
                second.result(timeout=2)
            assert second.cancel() is False
            assert settled.result(timeout=1) == "settled"
            assert settled_calls == [1]
            assert queued_calls == []
            assert queued.cancelled() and queued.done()
            assert not running_node.done()
            running_release.set()
            assert running_node.result(timeout=2) == "running"
            assert running_calls == [1]
            queued.clear_state()
            later = RecursiveFuture(lambda value: value + "!", queued).set_name("later")
            assert pool.result(later, timeout=2) == "queued!"
            assert queued_calls == [1]
            running_node.clear_state()
            assert pool.result(running_node, timeout=2) == "running"
            assert running_calls == [1, 1]
            first_release.set()
            assert first.result(timeout=2) == "busy"
        finally:
            first_release.set()
            running_release.set()
            returns_release.set()


def test_busy_rejection_from_returned_work_releases_triggering_step_claim():
    # CP-066
    started = threading.Event()
    release = threading.Event()

    def busy_body():
        started.set()
        release.wait(5)
        return "busy"

    busy = RecursiveFuture(busy_body).set_name("busy")
    returns = RecursiveFuture(lambda: busy).set_name("returns")
    outer = RecursiveFuture(lambda value: value, returns).set_name("outer")
    with RecursivePool(1) as holder_pool, RecursivePool(2) as pool:
        try:
            first = holder_pool.submit(busy)
            assert started.wait(2)
            rejected = pool.submit(outer)
            with pytest.raises(BusyStepError):
                rejected.result(timeout=2)
            release.set()
            assert first.result(timeout=2) == "busy"
            assert pool.result(returns, timeout=2) == "busy"
        finally:
            release.set()


def test_cancel_queued_evaluation_before_worker_start():
    # CP-097
    started = threading.Event()
    release = threading.Event()

    def blocker_body():
        started.set()
        release.wait(5)
        return "blocker"

    blocker = RecursiveFuture(blocker_body).set_name("blocker")
    calls = []

    def queued_body():
        calls.append(1)
        return "queued"

    queued = RecursiveFuture(queued_body).set_name("queued")
    with RecursivePool(1) as pool:
        try:
            first = pool.submit(blocker)
            assert started.wait(2)
            second = pool.submit(queued)
            assert second.cancel() is True
            assert second.cancel() is False
            with pytest.raises(concurrent.futures.CancelledError):
                second.result(timeout=1)
            assert queued.cancelled() and queued.done()
            assert calls == []
            release.set()
            assert first.result(timeout=2) == "blocker"
            queued.clear_state()
            assert pool.result(queued, timeout=2) == "queued"
            assert calls == [1]
        finally:
            release.set()


def test_returned_work_self_cycle_raises_cycle_error():
    # CP-066, CP-098
    holder = []
    node = RecursiveFuture(lambda: holder[0]).set_name("self")
    holder.append(node)
    with RecursivePool(1) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.result(node, timeout=2)


def test_plain_future_returned_cycle_raises_cycle_error():
    # CP-066, CP-098
    first = concurrent.futures.Future()
    second = concurrent.futures.Future()
    first.set_result(second)
    second.set_result(first)
    node = RecursiveFuture(lambda: first).set_name("returns_plain")
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.result(node, timeout=2)


def test_plain_future_dependency_cycle_raises_cycle_error():
    # CP-066, CP-098
    first = concurrent.futures.Future()
    second = concurrent.futures.Future()
    first.set_result(second)
    second.set_result(first)
    node = RecursiveFuture(lambda value: value, first).set_name("depends_plain")
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.result(node, timeout=2)


def test_validate_accepts_recorded_returned_edges_then_evaluation_raises_cycle_error():
    # CP-098, CP-066
    a = RecursiveFuture(lambda: b).set_name("a")
    b = RecursiveFuture(lambda: a).set_name("b")
    a.run()
    b.run()
    assert a.returned_dependency is b
    assert b.returned_dependency is a
    assert validate(a) is None
    graph = RecursiveGraph(a)
    assert graph.validate() is graph
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.result(a, timeout=2)


def test_evaluation_done_callbacks_run_in_order_immediately_and_isolated():
    # CP-068
    started = threading.Event()
    gate = threading.Event()

    def slow():
        started.set()
        gate.wait(5)
        return 5

    node = RecursiveFuture(slow).set_name("slow")
    with RecursivePool(2) as pool:
        try:
            evaluation = pool.submit(node)
            assert started.wait(2)
            seen = []
            delivered = threading.Event()
            evaluation.add_done_callback(lambda e: seen.append(("first", e is evaluation)))
            evaluation.add_done_callback(
                lambda e: (_ for _ in ()).throw(RuntimeError("ignored"))
            )
            evaluation.add_done_callback(lambda e: seen.append(("second", e is evaluation)))
            evaluation.add_done_callback(lambda e: delivered.set())
            gate.set()
            assert evaluation.result(timeout=2) == 5
            assert delivered.wait(2)
            evaluation.add_done_callback(
                lambda e: seen.append(("after", e.result(timeout=1)))
            )
            assert seen == [("first", True), ("second", True), ("after", 5)]
            assert evaluation.cancel() is False
        finally:
            gate.set()


def test_evaluation_failure_cleans_pending_work_and_closes_handle():
    # CP-066
    bad = _RaisingPlainFuture()
    node = RecursiveFuture(lambda value: value, bad).set_name("root")
    with RecursivePool(1) as pool:
        evaluation = pool.submit(node)
        with pytest.raises(RuntimeError, match="callback registration failed"):
            evaluation.result(timeout=2)
    assert evaluation.done() and not evaluation.cancelled()
    assert evaluation.cancel() is False
    with RecursivePool(1) as pool:
        with pytest.raises(RuntimeError, match="callback registration failed"):
            pool.result(node, timeout=2)


def test_done_callback_reenters_evaluation_and_pool_without_deadlock():
    # CP-068
    gate = threading.Event()
    started = threading.Event()

    def slow():
        started.set()
        gate.wait(5)
        return 7

    node = RecursiveFuture(slow).set_name("slow")
    inner = RecursiveFuture(lambda: 41).set_name("inner")
    finished = threading.Event()
    observed = []
    with RecursivePool(2) as pool:
        try:
            evaluation = pool.submit(node)
            assert started.wait(2)

            def callback(handle):
                observed.append(("self", handle.result(timeout=1)))
                observed.append(("cancel", handle.cancel()))
                observed.append(("inner", pool.result(inner, timeout=2)))
                finished.set()

            evaluation.add_done_callback(callback)
            gate.set()
            assert finished.wait(3)
            assert evaluation.result(timeout=1) == 7
        finally:
            gate.set()
    assert observed == [("self", 7), ("cancel", False), ("inner", 41)]
