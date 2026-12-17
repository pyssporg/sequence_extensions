"""Named argument override: pre-bind merge, post-bind path invalidation, epochs."""

import threading
import time

import pytest

from sequence_extensions.futures import GraphFuture, GraphPool, shape


def _scale(value, factor):
    return value * factor


def _add(a, b):
    return a + b


def test_override_maps_named_argument_onto_positional_slot():  # CP-091
    base = GraphFuture(lambda: 10).set_name("base")
    left = GraphFuture(_scale, base, 2).set_name("left")

    returned = left.override(factor=4)

    assert returned is left
    assert left.arguments == {0: base, 1: 4}
    assert left.dependencies == [base]
    assert "factor" not in left.arguments


def test_override_maps_onto_existing_keyword_slot_and_adds_keyword():  # CP-091
    base = GraphFuture(lambda: 10).set_name("base")
    node = GraphFuture(_scale, value=base, factor=2).set_name("scale")
    node.override(factor=5)
    assert node.arguments == {"value": base, "factor": 5}
    assert node.dependencies == [base]

    def body(value, factor=1):
        return value * factor

    merged = GraphFuture(body, 3)
    merged.override(factor=4)
    assert merged.arguments == {0: 3, "factor": 4}
    assert merged.run() == 12


def test_override_handles_keyword_only_var_kwargs_and_positional_only():  # CP-091
    def keyword_only(value, *, factor=2):
        return value * factor

    node = GraphFuture(keyword_only, 3)
    node.override(factor=5)
    assert node.arguments == {0: 3, "factor": 5}
    assert node.run() == 15

    def var_kwargs(**options):
        return options

    options = GraphFuture(var_kwargs)
    options.override(answer=42)
    assert options.arguments == {"answer": 42}
    assert options.run() == {"answer": 42}

    def positional_only(value, /):
        return value

    positional = GraphFuture(positional_only, 3)
    positional.override(value=7)
    assert positional.arguments == {0: 7}
    assert positional.run() == 7

    appended = GraphFuture(positional_only)
    appended.override(value=9)
    assert appended.arguments == {0: 9}
    assert appended.run() == 9


def test_override_handles_uninspectable_callable_as_keyword():  # CP-091
    class Uninspectable:
        @property
        def __signature__(self):
            raise ValueError("no signature available")

        def __call__(self, **options):
            return options

    node = GraphFuture(Uninspectable())
    node.override(answer=42)
    assert node.arguments == {"answer": 42}
    assert node.run() == {"answer": 42}


def test_override_unknown_parameter_raises_type_error_naming_parameter():  # CP-091
    node = GraphFuture(_scale, 2, 3)
    with pytest.raises(TypeError, match="missing"):
        node.override(missing=1)
    assert node.arguments == {0: 2, 1: 3}


def test_override_rejects_reserved_option_names():  # CP-091
    node = GraphFuture(lambda x: x, 1)
    with pytest.raises(TypeError, match="reserved"):
        node.override(timeout=1)


def test_override_pre_bind_merges_arguments_and_recomputes_dependencies():  # CP-091
    first = GraphFuture(lambda: 5).set_name("first")
    second = GraphFuture(lambda: 7).set_name("second")
    node = GraphFuture(lambda x, y: x + y, first, 2)

    node.override(x=second)

    assert node.arguments == {0: second, 1: 2}
    assert node.dependencies == [second]
    with GraphPool(max_workers=1) as pool:
        assert pool.result(node, wait_timeout=5) == 9


def test_override_after_bind_reruns_only_invalidated_subtree():  # CP-091, CP-092
    calls = {"base": 0, "left": 0, "outer": 0, "right": 0, "total": 0, "inner": 0}

    def base_value():
        calls["base"] += 1
        return 10

    def left_scale(value, factor):
        calls["left"] += 1
        return value * factor

    def outer_value():
        calls["outer"] += 1

        def inner_value():
            calls["inner"] += 1
            return 20

        return GraphFuture(inner_value).set_name("inner")

    def right_scale(value, factor):
        calls["right"] += 1
        return value * factor

    def total_add(left, right):
        calls["total"] += 1
        return left + right

    with GraphPool(max_workers=4) as pool:
        base = GraphFuture(base_value).set_name("base")
        left = GraphFuture(left_scale, base, 2).set_name("left")
        outer = GraphFuture(outer_value).set_name("outer")
        right = GraphFuture(right_scale, outer, 3).set_name("right")
        total = GraphFuture(total_add, left, right).set_name("total")

        assert pool.result(total, wait_timeout=5) == 80
        assert calls == {
            "base": 1,
            "left": 1,
            "outer": 1,
            "right": 1,
            "total": 1,
            "inner": 1,
        }

        left.override(factor=4)
        assert pool.result(total, wait_timeout=5) == 100

    assert calls == {
        "base": 1,
        "left": 2,
        "outer": 1,
        "right": 1,
        "total": 2,
        "inner": 1,
    }


def test_override_on_upstream_invalidates_all_downstream_nodes():  # CP-092
    calls = {"base": 0, "left": 0, "right": 0, "total": 0}

    def base_value(value=10):
        calls["base"] += 1
        return value

    def left_scale(value, factor):
        calls["left"] += 1
        return value * factor

    def right_scale(value, factor):
        calls["right"] += 1
        return value * factor

    def total_add(left, right):
        calls["total"] += 1
        return left + right

    with GraphPool(max_workers=4) as pool:
        base = GraphFuture(base_value, 10).set_name("base")
        left = GraphFuture(left_scale, base, 2).set_name("left")
        right = GraphFuture(right_scale, base, 3).set_name("right")
        total = GraphFuture(total_add, left, right).set_name("total")
        assert pool.result(total, wait_timeout=5) == 50

        base.override(value=20)
        assert pool.result(total, wait_timeout=5) == 100

    assert calls == {"base": 2, "left": 2, "right": 2, "total": 2}


def test_override_in_flight_target_is_rejected_without_mutating_state():  # CP-092
    started = threading.Event()
    release = threading.Event()

    def body(value):
        started.set()
        release.wait(5)
        return value

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(body, 1).set_name("node")
        pool.bind(node)
        assert started.wait(5)

        with pytest.raises(RuntimeError, match="in-flight"):
            node.override(value=2)

        assert node.arguments == {0: 1}
        release.set()
        assert pool.result(node, wait_timeout=5) == 1


def test_override_rejects_in_flight_downstream_and_leaves_path_intact():  # CP-092
    total_started = threading.Event()
    total_release = threading.Event()
    calls = {"left": 0, "right": 0, "total": 0}

    def left_scale(value, factor):
        calls["left"] += 1
        return value * factor

    def right_scale(value, factor):
        calls["right"] += 1
        return value * factor

    def total_add(left, right):
        calls["total"] += 1
        total_started.set()
        total_release.wait(5)
        return left + right

    with GraphPool(max_workers=4) as pool:
        base = GraphFuture(lambda: 10).set_name("base")
        left = GraphFuture(left_scale, base, 2).set_name("left")
        right = GraphFuture(right_scale, base, 3).set_name("right")
        total = GraphFuture(total_add, left, right).set_name("total")
        pool.bind(total)
        assert total_started.wait(5)

        with pytest.raises(RuntimeError, match="in-flight"):
            left.override(factor=5)

        assert left.arguments == {0: base, 1: 2}
        total_release.set()
        assert pool.result(total, wait_timeout=5) == 50


def test_override_returned_inner_graph_survives_rerun_without_stale_edge():  # CP-088, CP-092
    calls = {"outer": [], "inner": []}

    def outer_body(value=20):
        calls["outer"].append(value)

        def inner_body():
            calls["inner"].append(value)
            return value

        return GraphFuture(inner_body).set_name("inner")

    with GraphPool(max_workers=2) as pool:
        outer = GraphFuture(outer_body, 20).set_name("outer")
        right = GraphFuture(_scale, outer, 3).set_name("right")
        assert pool.result(right, wait_timeout=5) == 60
        old_inner = outer._returned_future
        assert old_inner is not None

        outer.override(value=30)
        assert pool.result(right, wait_timeout=5) == 90
        new_inner = outer._returned_future
        assert new_inner is not None
        assert new_inner is not old_inner

        snapshot = shape.snapshot(right)
        assert new_inner in snapshot.nodes
        assert old_inner not in snapshot.nodes
        rendered = snapshot.render()
        assert "inner -> outer [returned]" in rendered
        assert "outer -> right [declared]" in rendered

    assert calls["outer"] == [20, 30]
    assert calls["inner"] == [20, 30]


def test_override_after_cancel_reruns_without_stale_attempt_completion():  # CP-092
    finished = threading.Event()
    release = threading.Event()
    started = threading.Event()
    calls = []

    def body(value):
        calls.append(value)
        if value == 1:
            started.set()
            release.wait(5)
            finished.set()
        return value * 10

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(body, 1).set_name("node")
        pool.bind(node)
        assert started.wait(5)
        assert node.cancel() is True
        node.override(value=2)
        release.set()
        assert finished.wait(5)
        time.sleep(0.05)
        assert pool.result(node, wait_timeout=5) == 20

    assert calls == [1, 2]


def test_override_epoch_guard_ignores_stale_forwarded_result():  # CP-092
    from sequence_extensions.futures._internal.chaining import Chaining

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(_scale, 10, 2).set_name("node")
        assert pool.result(node, wait_timeout=5) == 20
        stale_epoch = node._epoch
        node.override(factor=3)
        stale_inner = GraphFuture(lambda: 999)

        Chaining.forward_result(node, stale_inner.future, epoch=stale_epoch)
        assert node.done() is False
        assert pool.result(node, wait_timeout=5) == 30


def test_override_bound_to_unknown_pool_state_fails_cleanly():  # CP-091
    node = GraphFuture(lambda x: x, 1)
    node._bound_pool = object()
    with pytest.raises(RuntimeError, match="pool"):
        node.override(x=2)
    assert node.arguments == {0: 1}
