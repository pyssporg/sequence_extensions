"""Named argument override: pure state mutation and lazy re-evaluation."""

import concurrent.futures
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


def test_override_during_run_is_allowed_and_current_result_uses_snapshot():  # CP-092
    started = threading.Event()
    release = threading.Event()
    calls = []

    def body(value):
        calls.append(value)
        started.set()
        release.wait(5)
        return value

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(body, 1).set_name("node")
        pool.submit(node)
        assert started.wait(5)

        node.override(value=2)  # allowed during a running workflow
        assert node.arguments == {0: 2}
        current = pool.submit(node)  # joins the running old snapshot
        assert isinstance(current, concurrent.futures.Future)
        assert current is not node.future

        release.set()
        assert current.result(timeout=5) == 1
        assert pool.result(node, wait_timeout=5) == 2

    assert calls == [1, 2]


def test_override_during_run_updates_dependents_on_next_result():  # CP-092
    total_started = threading.Event()
    total_release = threading.Event()
    calls = {"base": 0, "left": 0, "right": 0, "total": 0}

    def base_value():
        calls["base"] += 1
        return 10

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
        base = GraphFuture(base_value).set_name("base")
        left = GraphFuture(left_scale, base, 2).set_name("left")
        right = GraphFuture(right_scale, base, 3).set_name("right")
        total = GraphFuture(total_add, left, right).set_name("total")
        pool.submit(total)
        assert total_started.wait(5)

        left.override(factor=5)  # allowed while total is running
        assert left.arguments == {0: base, 1: 5}
        current = pool.submit(total)
        total_release.set()
        assert current.result(timeout=5) == 50
        assert pool.result(total, wait_timeout=5) == 80

    assert calls == {"base": 1, "left": 2, "right": 1, "total": 2}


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
        pool.submit(node)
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
        assert pool.result(node, wait_timeout=5) == 30
        assert node._epoch != stale_epoch

        node.override(factor=4)
        with node._lock:
            node._reset_evaluation_state()
        stale_inner = GraphFuture(lambda: 999)
        Chaining.forward_result(node, stale_inner.future, epoch=stale_epoch)
        assert node.done() is False
        assert pool.result(node, wait_timeout=5) == 40


def test_reset_override_restores_explicit_input_and_function_default():  # CP-091
    def body(value, factor=2):
        return value * factor

    node = GraphFuture(body, 3)
    assert node.override(factor=5) is node
    assert node.arguments == {0: 3, "factor": 5}
    assert node.run() == 15

    assert node.reset_override("factor") is node
    assert node.arguments == {0: 3}
    assert node.run() == 6

    node.override(value=7)
    assert node.arguments == {0: 7}
    assert node.run() == 14

    assert node.reset_override("value") is node
    assert node.arguments == {0: 3}
    assert node.run() == 6

    keyword = GraphFuture(body, value=4)
    keyword.override(value=7)
    assert keyword.arguments == {"value": 7}
    assert keyword.reset_override("value") is keyword
    assert keyword.arguments == {"value": 4}
    assert keyword.run() == 8


def test_reset_override_mutable_objects_keep_reference_and_restore_baseline():  # CP-091
    baseline_input = []
    baseline_default = {"seed": 1}
    seen = []

    def body(items, options=baseline_default):
        seen.append((items, options))
        return items, options

    node = GraphFuture(body, baseline_input)
    override_input = []
    node.override(items=override_input)
    assert node.arguments[0] is override_input
    result = node.run()
    assert result[0] is override_input
    assert seen[-1][0] is override_input
    assert baseline_input == []

    node.reset_override("items")
    assert node.arguments[0] is baseline_input
    result = node.run()
    assert result[0] is baseline_input
    assert seen[-1][0] is baseline_input
    assert result[1] is baseline_default

    override_options = {"seed": 9}
    node.override(options=override_options)
    assert node.arguments["options"] is override_options
    assert node.run()[1] is override_options
    assert seen[-1][1] is override_options

    node.reset_override("options")
    assert "options" not in node.arguments
    assert node.run()[1] is baseline_default
    assert seen[-1][1] is baseline_default


def test_override_and_reset_futures_pre_bind_recompute_dependencies():  # CP-091
    def combine(value, extra=1):
        return value + extra

    baseline_input = GraphFuture(lambda: 3)
    node = GraphFuture(combine, baseline_input)
    assert node.dependencies == [baseline_input]

    replacement_default = concurrent.futures.Future()
    replacement_default.set_result(4)
    node.override(extra=replacement_default)
    assert node.arguments == {0: baseline_input, "extra": replacement_default}
    assert node.dependencies == [baseline_input, replacement_default]
    node.reset_override("extra")
    assert node.arguments == {0: baseline_input}
    assert node.dependencies == [baseline_input]

    replacement_input = concurrent.futures.Future()
    replacement_input.set_result(8)
    node.override(value=replacement_input)
    assert node.arguments == {0: replacement_input}
    assert node.dependencies == [replacement_input]
    node.reset_override("value")
    assert node.arguments == {0: baseline_input}
    assert node.dependencies == [baseline_input]

    default_future = GraphFuture(lambda: 10)
    defaulted = GraphFuture(combine, 1)
    defaulted.override(extra=default_future)
    assert defaulted.arguments == {0: 1, "extra": default_future}
    assert defaulted.dependencies == [default_future]
    defaulted.reset_override("extra")
    assert defaulted.arguments == {0: 1}
    assert defaulted.dependencies == []


def test_post_bind_future_override_and_reset_swaps_dependencies():  # CP-092
    calls = []

    def combine(value, extra=100):
        calls.append((value, extra))
        return value + extra

    baseline_input = GraphFuture(lambda: 1)
    with GraphPool(max_workers=4) as pool:
        node = GraphFuture(combine, baseline_input)
        assert pool.result(node, wait_timeout=5) == 101
        assert node.dependencies == [baseline_input]

        replacement_input = GraphFuture(lambda: 2)
        node.override(value=replacement_input)
        assert node.arguments == {0: replacement_input}
        assert node.dependencies == [replacement_input]
        assert pool.result(node, wait_timeout=5) == 102

        node.reset_override("value")
        assert node.arguments == {0: baseline_input}
        assert node.dependencies == [baseline_input]
        assert pool.result(node, wait_timeout=5) == 101

        replacement_default = concurrent.futures.Future()
        replacement_default.set_result(20)
        node.override(extra=replacement_default)
        assert node.arguments == {0: baseline_input, "extra": replacement_default}
        assert node.dependencies == [baseline_input, replacement_default]
        assert pool.result(node, wait_timeout=5) == 21

        node.reset_override("extra")
        assert node.arguments == {0: baseline_input}
        assert node.dependencies == [baseline_input]
        assert pool.result(node, wait_timeout=5) == 101

    assert calls == [(1, 100), (2, 100), (1, 100), (1, 20), (1, 100)]


def test_active_override_persists_across_upstream_reexecutions():  # CP-092
    calls = []

    def source(value):
        calls.append(("source", value))
        return value

    def consumer(value, factor=2):
        calls.append(("consumer", value, factor))
        return value * factor

    with GraphPool(max_workers=2) as pool:
        source_node = GraphFuture(source, 1).set_name("source")
        node = GraphFuture(consumer, source_node).set_name("consumer")
        assert pool.result(node, wait_timeout=5) == 2
        node.override(factor=5)
        assert pool.result(node, wait_timeout=5) == 5

        source_node.override(value=2)
        assert pool.result(node, wait_timeout=5) == 10
        source_node.override(value=3)
        assert pool.result(node, wait_timeout=5) == 15

        consumer_calls = [call for call in calls if call[0] == "consumer"]
        assert consumer_calls == [
            ("consumer", 1, 2),
            ("consumer", 1, 5),
            ("consumer", 2, 5),
            ("consumer", 3, 5),
        ]

        node.reset_override("factor")
        source_node.override(value=4)
        assert pool.result(node, wait_timeout=5) == 8

    consumer_calls = [call for call in calls if call[0] == "consumer"]
    assert consumer_calls == [
        ("consumer", 1, 2),
        ("consumer", 1, 5),
        ("consumer", 2, 5),
        ("consumer", 3, 5),
        ("consumer", 4, 2),
    ]
    source_calls = [call for call in calls if call[0] == "source"]
    assert source_calls == [
        ("source", 1),
        ("source", 2),
        ("source", 3),
        ("source", 4),
    ]


def test_standalone_run_sees_revision_after_override_and_reset():  # CP-091, CP-093
    calls = []

    def body(value, factor=2):
        calls.append((value, factor))
        return value * factor

    node = GraphFuture(body, 3)
    assert node.run() == 6
    assert calls == [(3, 2)]

    node.override(factor=4)
    assert node.run() == 12
    assert calls[-1] == (3, 4)

    node.reset_override("factor")
    assert node.run() == 6
    assert calls[-1] == (3, 2)

    node.override(value=5)
    assert node.run() == 10
    assert calls[-1] == (5, 2)

    node.reset_override("value")
    assert node.run() == 6
    assert calls[-1] == (3, 2)
    assert node._default_arguments == {0: 3}


def test_reset_override_after_bind_reruns_only_invalidated_path():  # CP-092
    calls = {"base": 0, "left": 0, "right": 0, "total": 0}

    def base_value(value=10):
        calls["base"] += 1
        return value

    def left_scale(value, factor=2):
        calls["left"] += 1
        return value * factor

    def right_scale(value, factor=3):
        calls["right"] += 1
        return value * factor

    def total_add(left, right):
        calls["total"] += 1
        return left + right

    with GraphPool(max_workers=4) as pool:
        base = GraphFuture(base_value, 10).set_name("base")
        left = GraphFuture(left_scale, base).set_name("left")
        right = GraphFuture(right_scale, base).set_name("right")
        total = GraphFuture(total_add, left, right).set_name("total")
        assert pool.result(total, wait_timeout=5) == 50

        left.override(factor=5)
        assert pool.result(total, wait_timeout=5) == 80
        left.reset_override("factor")
        assert left.arguments == {0: base}
        assert pool.result(total, wait_timeout=5) == 50

    assert calls == {"base": 1, "left": 3, "right": 1, "total": 3}


def test_reset_override_during_run_is_allowed_and_current_result_uses_snapshot():  # CP-092
    started = threading.Event()
    release = threading.Event()

    def body(value, factor=2):
        started.set()
        release.wait(5)
        return value * factor

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(body, 1).set_name("node")
        node.override(factor=3)
        pool.submit(node)
        assert started.wait(5)

        node.reset_override("factor")  # allowed during a running workflow
        assert node.arguments == {0: 1}
        current = pool.submit(node)
        release.set()
        assert current.result(timeout=5) == 3
        assert pool.result(node, wait_timeout=5) == 2


def test_reset_override_during_run_updates_dependent_on_next_result():  # CP-092
    total_started = threading.Event()
    total_release = threading.Event()
    calls = {"base": 0, "left": 0, "total": 0}

    def base_value():
        calls["base"] += 1
        return 10

    def left_scale(value, factor=2):
        calls["left"] += 1
        return value * factor

    def total_add(left):
        calls["total"] += 1
        total_started.set()
        total_release.wait(5)
        return left

    with GraphPool(max_workers=4) as pool:
        base = GraphFuture(base_value).set_name("base")
        left = GraphFuture(left_scale, base).set_name("left")
        left.override(factor=5)
        total = GraphFuture(total_add, left).set_name("total")
        pool.submit(total)
        assert total_started.wait(5)

        left.reset_override("factor")  # allowed while total is running
        assert left.arguments == {0: base}
        current = pool.submit(total)
        total_release.set()
        assert current.result(timeout=5) == 50
        assert pool.result(total, wait_timeout=5) == 20

    assert calls == {"base": 1, "left": 2, "total": 2}


def test_reset_override_rejects_unknown_and_reserved_names_without_mutation():  # CP-091
    node = GraphFuture(_scale, 2, factor=3)
    node.override(factor=5)
    with pytest.raises(TypeError, match="does not accept parameter 'missing'"):
        node.reset_override("missing")
    assert node.arguments == {0: 2, "factor": 5}
    with pytest.raises(TypeError, match="reserved"):
        node.reset_override("timeout")
    assert node.arguments == {0: 2, "factor": 5}

    assert node.reset_override("factor") is node
    assert node.arguments == {0: 2, "factor": 3}

    def keyword_only(value, *, factor=2):
        return value * factor

    keyword_node = GraphFuture(keyword_only, 3)
    keyword_node.override(factor=5)
    keyword_node.reset_override("factor")
    assert keyword_node.arguments == {0: 3}
    assert keyword_node.run() == 6

    untouched = GraphFuture(keyword_only, 3)
    assert untouched.reset_override("factor") is untouched
    assert untouched.arguments == {0: 3}

    def var_kwargs(**options):
        return options

    options = GraphFuture(var_kwargs, answer=1)
    options.override(answer=2)
    options.reset_override("answer")
    assert options.arguments == {"answer": 1}
    options.reset_override("extra")
    assert options.arguments == {"answer": 1}

    with GraphPool(max_workers=1) as pool:
        bound = GraphFuture(_scale, 2, factor=3)
        assert pool.result(bound, wait_timeout=5) == 6
        settled = bound.future
        with pytest.raises(TypeError, match="missing"):
            bound.reset_override("missing")
        with pytest.raises(TypeError, match="reserved"):
            bound.reset_override("timeout")
        assert bound.arguments == {0: 2, "factor": 3}
        assert bound.future is settled


def test_reset_override_positional_only_slots():  # CP-091
    def positional_default(value=5, /):
        return value

    explicit = GraphFuture(positional_default, 3)
    explicit.override(value=7)
    assert explicit.arguments == {0: 7}
    assert explicit.reset_override("value") is explicit
    assert explicit.arguments == {0: 3}
    assert explicit.run() == 3

    defaulted = GraphFuture(positional_default)
    defaulted.override(value=9)
    assert defaulted.arguments == {0: 9}
    assert defaulted.run() == 9
    defaulted.reset_override("value")
    assert defaulted.arguments == {}
    defaulted.reset_override("value")
    assert defaulted.arguments == {}
    assert defaulted.run() == 5

    def two_defaults(a=1, b=2, /):
        return a + b

    padded = GraphFuture(two_defaults)
    with pytest.raises(TypeError, match="positional-only"):
        padded.override(b=5)
    assert padded.arguments == {}
    padded.reset_override("b")
    assert padded.arguments == {}


def test_reset_override_invalidates_returned_edge_dependents():  # CP-092
    calls = {"outer": [], "inner": []}

    def outer_body(value=20):
        calls["outer"].append(value)

        def inner_body():
            calls["inner"].append(value)
            return value

        return GraphFuture(inner_body).set_name("inner")

    with GraphPool(max_workers=2) as pool:
        outer = GraphFuture(outer_body, 20).set_name("outer")
        outer.override(value=30)
        right = GraphFuture(_scale, outer, 3).set_name("right")
        assert pool.result(right, wait_timeout=5) == 90

        outer.reset_override("value")
        assert pool.result(right, wait_timeout=5) == 60

    assert calls["outer"] == [30, 20]
    assert calls["inner"] == [30, 20]


def test_argument_mutation_is_pure_and_bumps_revision():  # CP-091
    node = GraphFuture(_scale, 2, factor=3)
    assert node.run() == 6
    future = node.future
    epoch = node._epoch
    started = node._started
    queued = node._queued
    evaluated_revision = node._evaluated_revision
    requested = node._evaluation_requested
    revision = node._revision

    node.override(factor=4)
    assert node._revision == revision + 1
    assert node.future is future
    assert node._epoch == epoch
    assert node._started is started
    assert node._queued is queued
    assert node._evaluated_revision == evaluated_revision
    assert node._evaluation_requested is requested
    assert node.run() == 8

    node.reset_override("factor")
    assert node._revision == revision + 2

    node.override_arguments(2, factor=5)
    assert node.arguments == {0: 2, "factor": 5}
    assert node.run() == 10

    node.reset_arguments()
    assert node.arguments == {0: 2, "factor": 3}
    assert node.run() == 6
