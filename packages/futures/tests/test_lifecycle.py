"""Lifecycle callbacks, argument overrides, and standalone run."""

import threading
from concurrent.futures import CancelledError

import pytest

from sequence_extensions import GraphFuture, GraphPool


def _forty_one_plus_one():
    return 42


def test_lifecycle_callbacks_fire_once_in_order_on_success():  # CP-089
    events = []
    node = GraphFuture(
        lambda: events.append("body") or 7,
        on_start=lambda n: events.append(("start", n.done())),
        on_end=lambda n: events.append(("end", n.succeeded())),
        on_error=lambda n, e: events.append(("error", e)),
    )
    assert node.run() == 7
    assert events == [("start", False), "body", ("end", True)]


def test_lifecycle_callbacks_fire_error_then_end_on_exception():  # CP-089
    events = []
    boom = RuntimeError("boom")

    def body():
        raise boom

    node = GraphFuture(
        body,
        on_start=lambda n: events.append("start"),
        on_end=lambda n: events.append("end"),
        on_error=lambda n, e: events.append(("error", e)),
    )
    with pytest.raises(RuntimeError, match="boom"):
        node.run()
    assert events == ["start", ("error", boom), "end"]


def test_lifecycle_callbacks_swallow_hook_exceptions():  # CP-089
    def boom(n):
        raise RuntimeError("hook exploded")

    node = GraphFuture(lambda: 1, on_start=boom, on_end=boom, on_error=boom)
    assert node.run() == 1


def test_lifecycle_callbacks_do_not_fire_for_pending_cancelled_node():  # CP-089
    events = []
    node = GraphFuture(
        lambda: events.append("body"),
        on_start=lambda n: events.append("start"),
        on_end=lambda n: events.append("end"),
        on_error=lambda n, e: events.append(("error", e)),
    )
    assert node.cancel() is True
    assert events == []


def test_lifecycle_callbacks_fire_start_then_end_when_cancelled_after_start():  # CP-089
    started = threading.Event()
    release = threading.Event()
    events = []

    def body():
        events.append("body")
        started.set()
        release.wait(5)
        return "late"

    node = GraphFuture(
        body,
        on_start=lambda n: events.append("start"),
        on_end=lambda n: events.append("end"),
        on_error=lambda n, e: events.append(("error", e)),
    )
    with GraphPool(max_workers=1) as pool:
        pool.submit(node)
        try:
            assert started.wait(5)
            assert node.cancel() is True
            assert node.cancelled() is True
            assert events == ["start", "body", "end"]
        finally:
            release.set()
    assert events == ["start", "body", "end"]


def test_lifecycle_callbacks_do_not_fire_when_dependency_fails():  # CP-089
    events = []

    def fails():
        raise RuntimeError("boom")

    with GraphPool(max_workers=2) as pool:
        failed = GraphFuture(fails)
        dependent = GraphFuture(
            lambda value: value,
            failed,
            on_start=lambda n: events.append("start"),
            on_end=lambda n: events.append("end"),
            on_error=lambda n, e: events.append(("error", e)),
        )
        pool.submit(dependent)
        with pytest.raises(RuntimeError, match="boom"):
            failed.result(wait_timeout=5)
        with pytest.raises(CancelledError):
            dependent.result(wait_timeout=5)
    assert events == []


def test_lifecycle_callbacks_fire_again_after_override_and_reset():  # CP-089, CP-092
    events = []
    node = GraphFuture(
        lambda value, factor: value * factor,
        2,
        3,
        on_start=lambda n: events.append("start"),
        on_end=lambda n: events.append("end"),
        on_error=lambda n, e: events.append(("error", e)),
    )
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node, wait_timeout=5) == 6
        assert events == ["start", "end"]
        node.override(factor=5)
        assert pool.result(node, wait_timeout=5) == 10
        assert events == ["start", "end", "start", "end"]
        node.reset_override("factor")
        assert pool.result(node, wait_timeout=5) == 6
    assert events == ["start", "end"] * 3


def test_override_arguments_recomputes_dependencies():  # CP-091
    dep = GraphFuture(lambda: 5)
    node = GraphFuture(lambda x: x * 2, 1, dep)
    assert node.dependencies == [dep]
    other = GraphFuture(lambda: 7)
    node.override_arguments(other)
    assert node.arguments == {0: other}
    assert node.dependencies == [other]
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node) == 14


def test_override_arguments_wholesale_replacement():  # CP-091
    node = GraphFuture(lambda x, y: x + y, 1, 2)
    node.override_arguments(y=20, x=10)
    assert node.arguments == {"y": 20, "x": 10}
    assert [sorted(node.arguments)] == [["x", "y"]]
    assert node.run() == 30


def test_override_arguments_rejects_reserved_names():  # CP-091
    node = GraphFuture(lambda x: x, 1)
    with pytest.raises(TypeError, match="reserved"):
        node.override_arguments(timeout=1)


def test_override_arguments_works_after_submit():  # CP-091
    node = GraphFuture(lambda x: x, 1)
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node) == 1
        node.override_arguments(2)
        assert node.arguments == {0: 2}
        assert pool.result(node) == 2


def test_reset_arguments_restores_construction_arguments():  # CP-091
    node = GraphFuture(lambda x, y: x + y, 1, y=2)
    node.override_arguments(10, y=20)
    assert node.arguments == {0: 10, "y": 20}
    node.reset_arguments()
    assert node.arguments == {0: 1, "y": 2}
    assert node.run() == 3


def test_reset_arguments_recomputes_dependencies():  # CP-091
    dep = GraphFuture(lambda: 5)
    node = GraphFuture(lambda x: x * 2, dep)
    assert node.dependencies == [dep]
    other = GraphFuture(lambda: 7)
    node.override_arguments(other)
    assert node.dependencies == [other]
    node.reset_arguments()
    assert node.dependencies == [dep]
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node) == 10


def test_reset_arguments_works_after_submit():  # CP-091
    node = GraphFuture(lambda x: x, 1)
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node) == 1
        node.override_arguments(2)
        assert pool.result(node) == 2
        node.reset_arguments()
        assert node.arguments == {0: 1}
        assert pool.result(node) == 1


def test_run_executes_standalone_without_binding():  # CP-093
    node = GraphFuture(lambda x, y: x + y, 2, 40)
    assert node.run() == 42


def test_repeated_run_executes_body_again():  # CP-093
    calls = []

    def body():
        calls.append("ran")
        return len(calls)

    node = GraphFuture(body)
    assert node.run() == 1
    assert node.run() == 2
    assert calls == ["ran", "ran"]


def test_run_fires_lifecycle_and_attempt_hooks_again_on_each_execution():  # CP-089, CP-090, CP-093
    events = []
    node = GraphFuture(
        lambda: 7,
        on_start=lambda n: events.append("start"),
        on_end=lambda n: events.append("end"),
        on_error=lambda n, e: events.append(("error", e)),
        on_attempt=lambda a, s, e, d: events.append((a, s)),
    )
    assert node.run() == 7
    assert node.run() == 7
    assert events == ["start", (1, "ok"), "end", "start", (1, "ok"), "end"]


def test_run_after_failure_executes_again():  # CP-093
    calls = []

    def body():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("boom")
        return len(calls)

    node = GraphFuture(body)
    with pytest.raises(RuntimeError, match="boom"):
        node.run()
    assert node.succeeded() is False
    assert node.run() == 2
    assert calls == [1, 1]
    assert node.succeeded() is True


def test_run_after_cancellation_executes_again():  # CP-093, CP-101
    calls = []
    node = GraphFuture(lambda: calls.append(1) or len(calls))
    assert node.cancel() is True
    assert node.cancelled() is True
    assert node.run() == 1
    assert calls == [1]


def test_run_after_state_clear_executes_again():  # CP-093, CP-101
    calls = []
    node = GraphFuture(lambda: calls.append(1) or len(calls))
    assert node.run() == 1
    with node._lock:
        node._reset_evaluation_state()
    assert node.done() is False
    with pytest.raises(RuntimeError, match="not been evaluated"):
        node.result()
    assert node.run() == 2
    assert calls == [1, 1]


def test_stale_old_attempt_cannot_settle_new_run():  # CP-093
    started = threading.Event()
    release = threading.Event()
    calls = []

    def body(value):
        calls.append(value)
        if value == 1:
            started.set()
            release.wait(5)
        return value

    node = GraphFuture(body, 1)
    old_epoch = node._epoch
    old_thread = threading.Thread(target=lambda: node.execute(epoch=old_epoch))
    old_thread.start()
    try:
        assert started.wait(5)
        node.override(value=2)
        assert node.run() == 2
        release.set()
        old_thread.join(5)
        assert not old_thread.is_alive()
        assert node.result() == 2
        assert node.future.result() == 2
        assert calls == [1, 2]
    finally:
        release.set()
        old_thread.join(5)


def test_run_works_on_a_node_used_by_a_pool():  # CP-091, CP-093
    node = GraphFuture(lambda x=1: x)
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node) == 1
        assert node.run() == 1
        node.override(x=5)
        assert pool.result(node) == 5
        assert node.run() == 5


def test_run_respects_guard():  # CP-093
    node = GraphFuture(
        lambda: 1,
        guard=lambda n: (_ for _ in ()).throw(RuntimeError("deadlocked")),
    )
    with pytest.raises(RuntimeError, match="deadlocked"):
        node.run()


def test_run_invokes_guard_before_each_fresh_execution():  # CP-093
    seen = []
    node = GraphFuture(lambda: 1, guard=lambda n: seen.append(n.done()))
    assert node.run() == 1
    assert node.run() == 1
    assert seen == [False, False]


def test_run_supports_process_mode():  # CP-093
    node = GraphFuture(_forty_one_plus_one, process=True)
    assert node.run() == 42


def test_run_returns_returned_graph_future_exactly_without_scheduling():  # CP-093, CP-095
    calls = []

    def inner_body():
        calls.append("inner")
        return 1

    inner = GraphFuture(inner_body)
    node = GraphFuture(lambda: inner)
    assert node.run() is inner
    assert node.future.result() is inner
    assert calls == []
    assert inner.done() is False


def test_result_before_evaluation_raises_plain_runtime_error():  # CP-068
    node = GraphFuture(lambda: 1)
    with pytest.raises(RuntimeError, match="pool.result") as caught:
        node.result()
    assert type(caught.value) is RuntimeError
