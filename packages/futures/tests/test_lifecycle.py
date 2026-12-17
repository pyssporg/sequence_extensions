"""Lifecycle callbacks, argument overrides, and standalone run."""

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
    node = GraphFuture(lambda: events.append("body"), on_start=lambda n: events.append("start"))
    node.cancel()
    assert events == []


def test_lifecycle_callbacks_fire_on_end_without_error_when_cancelled_after_start():  # CP-089
    events = []

    def body():
        events.append("body")
        return 1

    node = GraphFuture(
        body,
        on_start=lambda n: events.append("start"),
        on_end=lambda n: events.append("end"),
        on_error=lambda n, e: events.append("error"),
    )
    node.cancel()  # before run: no lifecycle at all
    assert events == []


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


def test_run_executes_standalone_without_binding():
    node = GraphFuture(lambda x, y: x + y, 2, 40)
    assert node.run() == 42


def test_run_twice_settles_once():
    calls = []

    def body():
        calls.append("ran")
        return 1

    node = GraphFuture(body)
    assert node.run() == 1
    assert node.run() == 1
    assert calls == ["ran"]


def test_run_works_on_a_node_used_by_a_pool():
    node = GraphFuture(lambda x=1: x)
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node) == 1
        assert node.run() == 1
        node.override(x=5)
        assert pool.result(node) == 5
        assert node.run() == 5


def test_run_respects_guard():
    node = GraphFuture(
        lambda: 1,
        guard=lambda n: (_ for _ in ()).throw(RuntimeError("deadlocked")),
    )
    with pytest.raises(RuntimeError, match="deadlocked"):
        node.run()


def test_run_supports_process_mode():
    node = GraphFuture(_forty_one_plus_one, process=True)
    assert node.run() == 42


def test_chained_run_raises_plain_runtime_error_for_returned_graph_future():
    inner = GraphFuture(lambda: 1)
    node = GraphFuture(lambda: inner)
    with pytest.raises(RuntimeError, match="GraphPool") as caught:
        node.run()
    assert type(caught.value) is RuntimeError


def test_result_before_evaluation_raises_plain_runtime_error():
    node = GraphFuture(lambda: 1)
    with pytest.raises(RuntimeError, match="pool.result") as caught:
        node.result()
    assert type(caught.value) is RuntimeError
