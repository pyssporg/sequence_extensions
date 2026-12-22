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


def test_on_resolved_reports_each_node_resolved_outcome_once():
    events = []

    def observe(label):
        def hook(step, status, value, error, origin):
            events.append((label, status, value, error, origin))
        return hook

    leaf = RecursiveFuture(lambda: 2, on_resolved=observe("leaf")).set_name("leaf")
    composite = RecursiveFuture(
        lambda: leaf, on_resolved=observe("composite")
    ).set_name("composite")
    root = RecursiveFuture(
        lambda x: x + 1, composite, on_resolved=observe("root")
    ).set_name("root")
    with RecursivePool(2) as pool:
        assert pool.result(root) == 3
    labels = ("leaf", "composite", "root")
    counts = {label: sum(1 for event in events if event[0] == label) for label in labels}
    assert counts == {"leaf": 1, "composite": 1, "root": 1}
    by_label = {
        label: (status, value, error, origin)
        for label, status, value, error, origin in events
    }
    assert by_label == {
        "leaf": ("ok", 2, None, None),
        "composite": ("ok", 2, None, None),
        "root": ("ok", 3, None, None),
    }


def test_on_resolved_reports_error_and_cancelled_origin():
    events = []

    def observe(step, status, value, error, origin):
        events.append((step.name, status, value, error, origin))

    def boom():
        raise ValueError("boom")

    failed = RecursiveFuture(boom, on_resolved=observe).set_name("failed")
    dependent = RecursiveFuture(
        lambda x: x, failed, on_resolved=observe
    ).set_name("dependent")
    with RecursivePool(2) as pool:
        evaluation = pool.submit(dependent)
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result()
    by_name = {
        name: (status, value, error, origin)
        for name, status, value, error, origin in events
    }
    status, value, error, origin = by_name["failed"]
    assert status == "error" and value is None and isinstance(error, ValueError)
    assert origin is not None and origin.step is failed
    status, value, error, origin = by_name["dependent"]
    assert status == "cancelled" and value is None and error is None
    assert origin is not None and origin.step is failed
    assert isinstance(origin.error, ValueError)


def test_bound_concurrency():
    # CP-066
    active = 0
    peak = 0
    lock = threading.Lock()
    release = threading.Event()
    at_bound = threading.Event()

    def worker():
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            if active == 2:
                at_bound.set()
        release.wait(5)
        with lock:
            active -= 1
        return 1

    nodes = [RecursiveFuture(worker) for _ in range(4)]
    root = RecursiveFuture(lambda *values: sum(values), *nodes)
    with RecursivePool(2) as pool:
        evaluation = pool.submit(root)
        try:
            assert at_bound.wait(2)
            assert peak == 2
        finally:
            release.set()
        assert evaluation.result(timeout=2) == 4
    assert peak == 2


def test_returned_work_resolves_to_final_value_and_shape_records_edge():
    # CP-066, CP-088
    inner = RecursiveFuture(lambda: 3).set_name("inner")
    outer = RecursiveFuture(lambda: inner).set_name("outer")
    with RecursivePool(2) as pool:
        assert pool.result(outer) == 3
    assert any(edge.kind == "returned" for edge in snapshot(outer).edges)


def test_returned_work_cycle_fails_during_evaluation():
    # CP-066, CP-088
    holder = []
    a = RecursiveFuture(lambda: holder[0])
    b = RecursiveFuture(lambda: holder[1])
    holder.extend([a, b])
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError):
            pool.result(a, timeout=2)


def test_failure_propagates_unchanged_cancels_dependents_only():
    # CP-066, CP-105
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
    # CP-066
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
    # CP-092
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


def test_evaluation_cancel_stops_pending_and_cancels_running_work():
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
        assert slow_node.cancelled()
        gate.set()
        with pytest.raises(concurrent.futures.CancelledError):
            slow_node.result(timeout=2)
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
    # CP-066
    external = concurrent.futures.Future()
    node = RecursiveFuture(lambda value: value, external)
    with RecursivePool(2) as pool:
        evaluation = pool.submit(node)
        external.set_exception(ValueError("external"))
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=2)
    assert node.cancelled()


def test_plain_future_dependency_cancelled_cancels_dependent():
    external = concurrent.futures.Future()
    node = RecursiveFuture(lambda value: value, external)
    with RecursivePool(2) as pool:
        evaluation = pool.submit(node)
        assert external.cancel()
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=2)
    assert node.cancelled()


def test_shared_plain_future_dependency_reused_in_one_evaluation():
    external = concurrent.futures.Future()
    first = RecursiveFuture(lambda value: value + 1, external)
    second = RecursiveFuture(lambda value: value + 2, external)
    root = RecursiveFuture(lambda a, b: (a, b), first, second)
    with RecursivePool(2) as pool:
        evaluation = pool.submit(root)
        external.set_result(10)
        assert evaluation.result(timeout=2) == (11, 12)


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
    # CP-066, CP-088
    holder = []
    node = RecursiveFuture(lambda: holder[0]).set_name("self")
    holder.append(node)
    with RecursivePool(1) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.result(node, timeout=2)


def test_plain_future_returned_cycle_raises_cycle_error():
    # CP-066, CP-088
    first = concurrent.futures.Future()
    second = concurrent.futures.Future()
    first.set_result(second)
    second.set_result(first)
    node = RecursiveFuture(lambda: first).set_name("returns_plain")
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.result(node, timeout=2)


def test_plain_future_dependency_cycle_raises_cycle_error():
    # CP-066, CP-088
    first = concurrent.futures.Future()
    second = concurrent.futures.Future()
    first.set_result(second)
    second.set_result(first)
    node = RecursiveFuture(lambda value: value, first).set_name("depends_plain")
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.result(node, timeout=2)


def test_validate_accepts_recorded_returned_edges_then_evaluation_raises_cycle_error():
    # CP-066, CP-088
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
    # CP-093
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
    # CP-093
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


def test_force_while_root_running_is_deferred_and_preserves_first_result():
    # CP-066, CP-092
    started = threading.Event()
    release = threading.Event()
    calls = []

    def body():
        index = len(calls) + 1
        calls.append(index)
        if index == 1:
            started.set()
            release.wait(5)
        return index

    root = RecursiveFuture(body).set_name("root")
    with RecursivePool(2) as pool:
        try:
            first = pool.submit(root)
            assert started.wait(2)
            forced = pool.submit(root, force=True)
            assert not forced.done()
            assert not forced.cancelled()
            rejected = pool.submit(root)
            with pytest.raises(BusyStepError):
                rejected.result(timeout=1)
            release.set()
            assert first.result(timeout=2) == 1
            assert not first.cancelled()
            assert first.exception() is None
            assert forced.result(timeout=2) == 2
            assert calls == [1, 2]
            assert pool.result(root, timeout=2) == 2
            assert calls == [1, 2]
        finally:
            release.set()


def test_repeated_deferred_force_requests_serialize():
    # CP-092
    calls = []
    started = [threading.Event() for _ in range(3)]
    gates = [threading.Event() for _ in range(3)]

    def body():
        index = len(calls)
        calls.append(index + 1)
        started[index].set()
        if index < 2:
            gates[index].wait(5)
        return index + 1

    root = RecursiveFuture(body).set_name("root")
    with RecursivePool(2) as pool:
        try:
            first = pool.submit(root)
            assert started[0].wait(2)
            second = pool.submit(root, force=True)
            third = pool.submit(root, force=True)
            assert not second.done() and not third.done()
            gates[0].set()
            assert first.result(timeout=2) == 1
            assert started[1].wait(2)
            assert not second.done()
            assert not third.done()
            gates[1].set()
            assert second.result(timeout=2) == 2
            assert third.result(timeout=2) == 3
            assert calls == [1, 2, 3]
            assert pool.result(root, timeout=2) == 3
            assert calls == [1, 2, 3]
        finally:
            for gate in gates:
                gate.set()


def test_cancel_deferred_force_evaluation_prevents_rerun():
    # CP-092, CP-097
    started = threading.Event()
    release = threading.Event()
    calls = []

    def body():
        calls.append(1)
        started.set()
        release.wait(5)
        return 1

    root = RecursiveFuture(body).set_name("root")
    with RecursivePool(2) as pool:
        try:
            first = pool.submit(root)
            assert started.wait(2)
            deferred = pool.submit(root, force=True)
            assert not deferred.done()
            assert deferred.cancel() is True
            assert deferred.cancel() is False
            assert deferred.done() and deferred.cancelled()
            with pytest.raises(concurrent.futures.CancelledError):
                deferred.result(timeout=1)
            release.set()
            assert first.result(timeout=2) == 1
            assert pool.result(root, timeout=2) == 1
            assert calls == [1]
        finally:
            release.set()


def test_mixed_returned_and_declared_cycle_raises_cycle_error_quickly():
    # CP-066, CP-088
    holder = []
    a = RecursiveFuture(lambda: holder[0]).set_name("a")
    b = RecursiveFuture(lambda value: value, a).set_name("b")
    holder.append(b)
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError):
            pool.result(a, timeout=1)

    c = RecursiveFuture(lambda value: value, None).set_name("c")
    d = RecursiveFuture(lambda: c).set_name("d")
    c.override_arguments(d)
    with RecursivePool(2) as pool:
        with pytest.raises(CycleError):
            pool.result(c, timeout=1)


def test_override_and_reset_invalidate_settled_outcome():
    # CP-092
    node = RecursiveFuture(lambda a, b=2: a + b, 1)
    assert node.run() == 3
    assert node.done() and node.result() == 3 and node.exception() is None
    node.override(a=10)
    assert node.revision == 1
    assert not node.done()
    with pytest.raises(RuntimeError):
        node.result()
    with pytest.raises(RuntimeError):
        node.exception()
    assert node.run() == 12
    node.reset_input("a")
    assert node.revision == 2
    assert not node.done()
    with pytest.raises(RuntimeError):
        node.result()
    with pytest.raises(RuntimeError):
        node.exception()
    assert node.run() == 3


def test_override_and_reset_clear_failure_origin():
    # CP-092, CP-105
    error = ValueError("cause")

    def bad():
        raise error

    failed = RecursiveFuture(bad).set_name("failed")
    dependent = RecursiveFuture(
        lambda value, flag=0: value, failed
    ).set_name("dependent")
    with RecursivePool(2) as pool:
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(dependent, timeout=2)
        assert dependent.cancelled()
        origin = RecursiveGraph(dependent).failure_origin(dependent)
        assert origin is not None and origin.step is failed and origin.error is error
        dependent.override(flag=1)
        assert dependent.failure_origin is None
        assert RecursiveGraph(dependent).failure_origin(dependent) is None
        assert not dependent.done() and not dependent.cancelled()
        with pytest.raises(RuntimeError):
            dependent.result()
        with pytest.raises(RuntimeError):
            dependent.exception()
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(dependent, timeout=2)
        assert RecursiveGraph(dependent).failure_origin(dependent) is not None
        dependent.reset_input("flag")
        assert dependent.failure_origin is None
        assert RecursiveGraph(dependent).failure_origin(dependent) is None
        assert not dependent.done() and not dependent.cancelled()
        with pytest.raises(RuntimeError):
            dependent.result()


def test_reset_input_reruns_changed_step_and_dependents_only():
    # CP-092
    calls = []

    def make(label, value):
        calls.append(label)
        return value

    source = RecursiveFuture(make, "source", 10).set_name("source")
    mid = RecursiveFuture(
        lambda value, offset=0: calls.append("mid") or value + offset, source
    ).set_name("mid")
    down = RecursiveFuture(
        lambda value: calls.append("down") or value * 2, mid
    ).set_name("down")
    other = RecursiveFuture(make, "other", "other").set_name("other")
    root = RecursiveFuture(
        lambda a, b: calls.append("root") or (a, b), down, other
    ).set_name("root")
    with RecursivePool(2) as pool:
        assert pool.result(root, timeout=2) == (20, "other")
        calls.clear()
        mid.override(offset=5)
        assert not mid.done()
        with pytest.raises(RuntimeError):
            mid.result()
        assert pool.result(root, timeout=2) == (30, "other")
        assert sorted(calls) == ["down", "mid", "root"]
        calls.clear()
        mid.reset_input("offset")
        assert mid.arguments == {0: source}
        assert not mid.done()
        assert pool.result(root, timeout=2) == (20, "other")
        assert sorted(calls) == ["down", "mid", "root"]


def test_running_pool_attempt_keeps_start_inputs_when_overridden():
    # CP-092
    started = threading.Event()
    release = threading.Event()
    calls = []

    def combine(value, offset=0):
        calls.append((value, offset))
        if len(calls) == 1:
            started.set()
            release.wait(5)
        return value + offset

    node = RecursiveFuture(combine, 1).set_name("node")
    with RecursivePool(2) as pool:
        try:
            evaluation = pool.submit(node)
            assert started.wait(2)
            node.override(offset=10)
            assert node.arguments == {0: 1, "offset": 10}
            release.set()
            assert evaluation.result(timeout=2) == 1
            assert not node.done()
            with pytest.raises(RuntimeError):
                node.result()
            assert pool.result(node, timeout=2) == 11
        finally:
            release.set()
    assert calls == [(1, 0), (1, 10)]


def test_unpack_collects_an_iterable_of_futures_into_a_result():
    # CP-066
    from sequence_extensions.futures import unpack

    first = RecursiveFuture(lambda: 1).set_name("first")
    second = RecursiveFuture(lambda: 2).set_name("second")
    collected = unpack([first, second])
    assert isinstance(collected, RecursiveFuture)
    with RecursivePool(2) as pool:
        assert pool.result(collected, timeout=2) == [1, 2]
        producer = RecursiveFuture(
            lambda: [RecursiveFuture(lambda: 3), RecursiveFuture(lambda: 4)]
        ).set_name("producer")
        via_step = RecursiveFuture(unpack, producer)
        assert pool.result(via_step, timeout=2) == [3, 4]
    with pytest.raises(TypeError, match="iterable"):
        unpack(3)


def test_returned_work_failure_propagates_and_records_failure_origin():
    # CP-066, CP-105
    error = ValueError("returned boom")

    def bad():
        raise error

    inner = RecursiveFuture(bad).set_name("inner")
    outer = RecursiveFuture(lambda: inner).set_name("outer")
    dependent = RecursiveFuture(lambda value: value, outer).set_name("dependent")
    with RecursivePool(2) as pool:
        with pytest.raises(ValueError) as raised:
            pool.result(outer, timeout=2)
        assert raised.value is error
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(dependent, timeout=2)
    origin = RecursiveGraph(dependent).failure_origin(dependent)
    assert origin is not None
    assert origin.step is inner
    assert origin.error is error


def test_returned_work_value_is_supplied_as_dependent_input():
    # CP-066
    seen = []
    inner = RecursiveFuture(lambda: 21).set_name("inner")
    producer = RecursiveFuture(lambda: inner).set_name("producer")
    consumer = RecursiveFuture(
        lambda value: seen.append(value) or value * 2, producer
    ).set_name("consumer")
    with RecursivePool(2) as pool:
        assert pool.result(consumer, timeout=2) == 42
    assert seen == [21]


def test_returned_plain_future_resolves_value_chain():
    # CP-066
    leaf = concurrent.futures.Future()
    middle = concurrent.futures.Future()
    middle.set_result(leaf)
    node = RecursiveFuture(lambda: middle).set_name("returns_plain")
    with RecursivePool(1) as pool:
        evaluation = pool.submit(node)
        leaf.set_result(41)
        assert evaluation.result(timeout=2) == 41


def test_returned_plain_future_cancelled_cancels_evaluation():
    returned = concurrent.futures.Future()
    node = RecursiveFuture(lambda: returned).set_name("returns_plain")
    with RecursivePool(1) as pool:
        evaluation = pool.submit(node)
        assert returned.cancel()
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=2)


def test_returned_plain_future_failure_reaches_caller():
    returned = concurrent.futures.Future()
    returned.set_exception(ValueError("returned"))
    node = RecursiveFuture(lambda: returned).set_name("returns_plain")
    with RecursivePool(1) as pool:
        with pytest.raises(ValueError, match="returned"):
            pool.result(node, timeout=2)


def test_returned_cancelled_node_propagates_cancellation():
    def bad():
        raise ValueError("boom")

    failing = RecursiveFuture(bad)
    child = RecursiveFuture(lambda value: value, failing)
    root = RecursiveFuture(lambda: child)
    with RecursivePool(2) as pool:
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(root, timeout=2)
    assert child.cancelled()


def test_observers_silent_for_dependency_and_queued_cancellation():
    # CP-089
    events = []
    error = ValueError("dependency failed")

    def bad():
        raise error

    failed = RecursiveFuture(bad).set_name("failed")
    dependent = RecursiveFuture(
        lambda value: value,
        failed,
        on_start=lambda node: events.append("dep-start"),
        on_end=lambda node: events.append("dep-end"),
        on_error=lambda node, exc: events.append("dep-error"),
    ).set_name("dependent")
    with RecursivePool(1) as pool:
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(dependent, timeout=2)
    assert dependent.cancelled()
    assert events == []

    started = threading.Event()
    release = threading.Event()

    def blocker_body():
        started.set()
        release.wait(5)
        return "blocker"

    blocker = RecursiveFuture(blocker_body).set_name("blocker")
    queued_events = []

    def queued_body():
        queued_events.append("body")
        return "queued"

    queued = RecursiveFuture(
        queued_body,
        on_start=lambda node: queued_events.append("start"),
        on_end=lambda node: queued_events.append("end"),
        on_error=lambda node, exc: queued_events.append("error"),
    ).set_name("queued")
    with RecursivePool(1) as pool:
        try:
            first = pool.submit(blocker)
            assert started.wait(2)
            queued_eval = pool.submit(queued)
            assert queued_eval.cancel() is True
            with pytest.raises(concurrent.futures.CancelledError):
                queued_eval.result(timeout=1)
            release.set()
            assert first.result(timeout=2) == "blocker"
        finally:
            release.set()
    assert queued.cancelled()
    assert queued_events == []


def test_direct_cancel_of_pool_running_node_cancels_evaluation():
    started = threading.Event()
    release = threading.Event()

    def slow():
        started.set()
        release.wait(5)
        return 1

    node = RecursiveFuture(slow)
    with RecursivePool(1) as pool:
        evaluation = pool.submit(node)
        try:
            assert started.wait(2)
            assert node.cancel() is True
            with pytest.raises(concurrent.futures.CancelledError):
                evaluation.result(timeout=2)
        finally:
            release.set()


def test_cancelling_one_evaluation_leaves_other_evaluations_intact():
    # CP-097
    started = threading.Event()
    release = threading.Event()

    def first_body():
        started.set()
        release.wait(5)
        return "first"

    first_node = RecursiveFuture(first_body).set_name("first")
    second_calls = []

    def second_body():
        second_calls.append(1)
        return "second"

    second_node = RecursiveFuture(second_body).set_name("second")
    third_calls = []

    def third_body():
        third_calls.append(1)
        return "third"

    third_node = RecursiveFuture(third_body).set_name("third")
    with RecursivePool(1) as pool:
        try:
            first = pool.submit(first_node)
            assert started.wait(2)
            second = pool.submit(
                RecursiveFuture(lambda value: value + "!", second_node)
            )
            third = pool.submit(third_node)
            assert second.cancel() is True
            assert second.done() and second.cancelled()
            with pytest.raises(concurrent.futures.CancelledError):
                second.result(timeout=1)
            assert not third.done()
            release.set()
            assert first.result(timeout=2) == "first"
            assert third.result(timeout=2) == "third"
        finally:
            release.set()
    assert second_node.cancelled() and second_node.done()
    assert second_calls == []
    assert third_calls == [1]


def test_declared_chain_override_clears_downstream_and_reuses_isolated_branch():
    calls = []

    def make(label, value):
        calls.append(label)
        return value

    upstream = RecursiveFuture(make, "upstream", 1).set_name("upstream")
    middle = RecursiveFuture(
        lambda value: calls.append("middle") or value + 1, upstream
    ).set_name("middle")
    isolated = RecursiveFuture(make, "isolated", 100).set_name("isolated")
    root = RecursiveFuture(
        lambda mid, other: calls.append("root") or (mid, other), middle, isolated
    ).set_name("root")
    with RecursivePool(2) as pool:
        old = pool.submit(root)
        assert old.result(timeout=2) == (2, 100)
        upstream.override_arguments("upstream", 10)
        for node in (upstream, middle, root):
            assert not node.done()
            with pytest.raises(RuntimeError):
                node.result()
        assert isolated.done() and isolated.result() == 100
        assert old.result(timeout=2) == (2, 100)
        calls.clear()
        assert pool.result(root, timeout=2) == (11, 100)
        assert sorted(calls) == ["middle", "root", "upstream"]
        calls.clear()
        upstream.override_policy(retries=1)
        for node in (upstream, middle, root):
            assert not node.done()
            with pytest.raises(RuntimeError):
                node.result()
        assert isolated.done() and isolated.result() == 100
        assert pool.result(root, timeout=2) == (11, 100)
        assert sorted(calls) == ["middle", "root", "upstream"]


def test_reset_input_arguments_and_policy_clear_downstream():
    upstream = RecursiveFuture(lambda value, offset=0: value + offset, 1).set_name(
        "upstream"
    )
    middle = RecursiveFuture(lambda value: value * 2, upstream).set_name("middle")
    root = RecursiveFuture(lambda value: value + 1, middle).set_name("root")
    with RecursivePool(2) as pool:
        assert pool.result(root, timeout=2) == 3
        upstream.override(offset=5)
        assert pool.result(root, timeout=2) == 13
        upstream.reset_input("offset")
        for node in (upstream, middle, root):
            assert not node.done()
        assert pool.result(root, timeout=2) == 3
        upstream.override_arguments(10)
        assert pool.result(root, timeout=2) == 21
        upstream.reset_arguments()
        for node in (upstream, middle, root):
            assert not node.done()
        assert pool.result(root, timeout=2) == 3
        upstream.override_policy(retries=1)
        for node in (upstream, middle, root):
            assert not node.done()
        assert pool.result(root, timeout=2) == 3
        upstream.reset_policy()
        for node in (upstream, middle, root):
            assert not node.done()
        assert pool.result(root, timeout=2) == 3


def test_override_on_failed_upstream_clears_dependent_failure_origin():
    error = ValueError("boom")

    def bad(value, flag=0):
        if flag:
            return value
        raise error

    upstream = RecursiveFuture(bad, "v").set_name("upstream")
    dependent = RecursiveFuture(lambda value: value, upstream).set_name("dependent")
    with RecursivePool(2) as pool:
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(dependent, timeout=2)
        assert dependent.failure_origin is not None
        upstream.override(flag=1)
        assert not upstream.done() and not dependent.done()
        assert dependent.failure_origin is None
        with pytest.raises(RuntimeError):
            dependent.result()
        assert pool.result(dependent, timeout=2) == "v"


def test_returned_work_edge_override_clears_outer_and_root_and_cleans_stale_edge():
    calls = []
    inner1 = RecursiveFuture(
        lambda value: calls.append("inner1") or value, 1
    ).set_name("inner1")
    inner2 = RecursiveFuture(
        lambda value: calls.append("inner2") or value, 100
    ).set_name("inner2")
    holder = [inner1]
    outer = RecursiveFuture(lambda: calls.append("outer") or holder[0]).set_name("outer")
    root = RecursiveFuture(
        lambda value: calls.append("root") or value * 2, outer
    ).set_name("root")
    with RecursivePool(2) as pool:
        assert pool.result(root, timeout=2) == 2
        assert outer.returned_dependency is inner1
        inner1.override_arguments(5)
        for node in (inner1, outer, root):
            assert not node.done()
            with pytest.raises(RuntimeError):
                node.result()
        assert pool.result(root, timeout=2) == 10
        holder[0] = inner2
        assert pool.result(root, timeout=2, force=True) == 200
        assert outer.returned_dependency is inner2
        inner1.override_arguments(7)
        assert not inner1.done()
        assert outer.done() and root.done()
        calls.clear()
        assert pool.result(root, timeout=2) == 200
        assert "inner1" not in calls


def test_shared_diamond_override_clears_all_and_force_reruns():
    calls = []
    a = RecursiveFuture(lambda offset=0: calls.append("a") or 1 + offset).set_name("a")
    b = RecursiveFuture(lambda value: calls.append("b") or value + 1, a).set_name("b")
    c = RecursiveFuture(lambda value: calls.append("c") or value + 2, a).set_name("c")
    root = RecursiveFuture(
        lambda left, right: calls.append("root") or left + right, b, c
    ).set_name("root")
    with RecursivePool(2) as pool:
        assert pool.result(root, timeout=2) == 5
        calls.clear()
        a.override(offset=10)
        for node in (a, b, c, root):
            assert not node.done()
            with pytest.raises(RuntimeError):
                node.result()
        assert pool.result(root, timeout=2) == 25
        assert sorted(calls) == ["a", "b", "c", "root"]
        calls.clear()
        assert pool.result(root, timeout=2) == 25
        assert calls == []
        assert pool.result(root, timeout=2, force=True) == 25
        assert sorted(calls) == ["a", "b", "c", "root"]
        assert calls.count("a") == 1


def test_override_during_running_dependent_clears_it_and_keeps_claims_until_release():
    started = threading.Event()
    release = threading.Event()
    calls = []

    def upstream_body(value):
        calls.append(("upstream", value))
        return value

    upstream = RecursiveFuture(upstream_body, 1).set_name("upstream")

    def slow(value):
        calls.append(("dependent", value))
        if value == 1:
            started.set()
            release.wait(5)
        return value * 10

    dependent = RecursiveFuture(slow, upstream).set_name("dependent")
    with RecursivePool(2) as pool:
        try:
            assert pool.result(upstream, timeout=2) == 1
            first = pool.submit(dependent)
            assert started.wait(2)
            upstream.override_arguments(2)
            assert not upstream.done() and not dependent.done()
            with pytest.raises(RuntimeError):
                dependent.result()
            rejected = pool.submit(dependent)
            with pytest.raises(BusyStepError):
                rejected.result(timeout=1)
            release.set()
            assert first.result(timeout=2) == 10
            assert not dependent.done()
            with pytest.raises(RuntimeError):
                dependent.result()
            assert pool.result(dependent, timeout=2) == 20
        finally:
            release.set()
    assert calls == [("upstream", 1), ("dependent", 1), ("upstream", 2), ("dependent", 2)]


def test_clear_state_remains_local_and_does_not_invalidate_dependents():
    upstream = RecursiveFuture(lambda value: value + 1, 1).set_name("upstream")
    dependent = RecursiveFuture(lambda value: value * 2, upstream).set_name("dependent")
    with RecursivePool(2) as pool:
        assert pool.result(dependent, timeout=2) == 4
    upstream.clear_state()
    assert not upstream.done()
    assert dependent.done() and dependent.result() == 4
