"""Tests for the ``shape`` module and its facade exports: declared and runtime shape."""

import concurrent.futures

import pytest

from sequence_extensions.futures import CycleError, GraphFuture, GraphPool, shape


def test_shape_declared_graph_reports_postorder_nodes_and_edges():  # CP-088
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda: 2)
    c = GraphFuture(lambda x, y: x + y, a, b)
    snapshot = shape.snapshot(c)
    assert snapshot.roots == (c,)
    assert snapshot.nodes == (a, b, c)
    assert [(edge.source, edge.target, edge.kind) for edge in snapshot.edges] == [
        (c, a, "declared"),
        (c, b, "declared"),
    ]
    assert snapshot.dependents == {a: (c,), b: (c,)}


def test_shape_over_multiple_roots_preserves_argument_order():  # CP-088
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda: 2)
    snapshot = shape.snapshot([a, b])
    assert snapshot.roots == (a, b)
    assert snapshot.nodes == (a, b)
    assert snapshot.edges == ()


def test_shape_omits_plain_future_dependencies():  # CP-088
    dep = concurrent.futures.Future()
    dep.set_result(1)
    node = GraphFuture(lambda x: x, dep)
    snapshot = shape.snapshot(node)
    assert snapshot.nodes == (node,)
    assert snapshot.edges == ()
    assert snapshot.dependents == {}


def test_shape_records_returned_graph_futures_after_run():  # CP-088
    inner = GraphFuture(lambda: 2)
    outer = GraphFuture(lambda: inner)
    with GraphPool(max_workers=1) as pool:
        assert pool.result(outer) == 2
    snapshot = shape.snapshot(outer)
    assert snapshot.nodes == (inner, outer)
    assert [(edge.source, edge.target, edge.kind) for edge in snapshot.edges] == [
        (outer, inner, "returned"),
    ]
    assert snapshot.dependents == {inner: (outer,)}


def test_shape_chain_visible_while_inner_future_is_still_pending():  # CP-088
    inner = GraphFuture(lambda: 2)
    outer = GraphFuture(lambda: inner)
    outer.execute()
    snapshot = shape.snapshot(outer)
    assert snapshot.nodes == (inner, outer)
    assert [(edge.source, edge.target, edge.kind) for edge in snapshot.edges] == [
        (outer, inner, "returned"),
    ]


def test_shape_of_unrun_graph_has_no_returned_edges():  # CP-088
    inner = GraphFuture(lambda: 2)
    outer = GraphFuture(lambda: inner)
    snapshot = shape.snapshot(outer)
    assert snapshot.roots == (outer,)
    assert snapshot.nodes == (outer,)
    assert snapshot.edges == ()


def test_shape_omits_plain_returned_futures():  # CP-088
    def body():
        future = concurrent.futures.Future()
        future.set_result(1)
        return future

    outer = GraphFuture(body)
    with GraphPool(max_workers=1) as pool:
        assert pool.result(outer) == 1
    snapshot = shape.snapshot(outer)
    assert snapshot.nodes == (outer,)
    assert snapshot.edges == ()


def test_shape_of_self_returned_future_raises_cycle_error():  # CP-088
    node = GraphFuture(lambda: 1)
    node._returned_future = node
    with pytest.raises(CycleError, match="cycle"):
        shape.snapshot(node)


def test_shape_names_are_promoted_on_the_facade():  # CP-088
    package = pytest.importorskip("sequence_extensions.futures")
    from sequence_extensions.futures import shape

    assert "Edge" in package.__all__
    assert "GraphShape" in package.__all__
    assert "snapshot" in package.__all__
    assert package.Edge is shape.Edge
    assert package.GraphShape is shape.GraphShape
    assert package.snapshot is shape.snapshot


def test_graph_render_and_to_dict_before_run_show_declared_edges_and_execute_nothing():  # CP-088, CP-103
    calls = []

    def base():
        calls.append("base")
        return 10

    def scale(value, factor):
        calls.append("scale")
        return value * factor

    def add(a, b):
        calls.append("add")
        return a + b

    base_node = GraphFuture(base).set_name("base")
    left = GraphFuture(scale, base_node, 2).set_name("left")
    total = GraphFuture(add, left, 1).set_name("total")

    rendered = total.graph()
    snapshot = shape.snapshot(total)
    data = snapshot.to_dict()

    assert calls == []
    assert rendered == snapshot.render()
    assert "[0] base (base)" in rendered
    assert "[1] left (scale)" in rendered
    assert "[2] total (add) [root]" in rendered
    assert "base -> left [declared]" in rendered
    assert "left -> total [declared]" in rendered
    assert "returned" not in rendered

    assert data["roots"] == [2]
    assert data["nodes"] == [
        {"index": 0, "name": "base", "function": "base"},
        {"index": 1, "name": "left", "function": "scale"},
        {"index": 2, "name": "total", "function": "add"},
    ]
    assert data["edges"] == [
        {"source": 0, "target": 1, "kind": "declared"},
        {"source": 1, "target": 2, "kind": "declared"},
    ]


def test_graph_render_shows_returned_edge_in_dataflow_direction_after_run():  # CP-088, CP-103
    inner = GraphFuture(lambda: 20).set_name("inner")
    outer = GraphFuture(lambda: inner).set_name("outer")

    before = outer.graph()
    assert "returned" not in before
    assert "inner" not in before

    with GraphPool(max_workers=1) as pool:
        assert pool.result(outer) == 20

    after = outer.graph()
    assert "inner -> outer [returned]" in after
    data = shape.snapshot(outer).to_dict()
    assert data["nodes"] == [
        {"index": 0, "name": "inner", "function": "<lambda>"},
        {"index": 1, "name": "outer", "function": "<lambda>"},
    ]
    assert data["roots"] == [1]
    assert data["edges"] == [{"source": 0, "target": 1, "kind": "returned"}]


def test_graph_render_duplicate_names_use_stable_indices_and_escape_names():  # CP-088, CP-103
    first = GraphFuture(lambda: 1).set_name("dup")
    second = GraphFuture(lambda: 1).set_name("dup")
    join = GraphFuture(lambda x, y: x + y, first, second).set_name("join node\nline2")
    snapshot = shape.snapshot(join)

    rendered = snapshot.render()
    assert rendered == join.graph()
    assert "dup#0 -> " in rendered
    assert "dup#1 -> " in rendered
    assert '"join node\\nline2"' in rendered
    assert "0x" not in rendered
    assert snapshot.to_dict()["nodes"][2]["name"] == "join node\nline2"


def test_graph_render_callable_without_name_is_deterministic():  # CP-088, CP-103
    class CallableBody:
        def __call__(self):
            return 1

    node = GraphFuture(CallableBody())
    rendered = node.graph()
    data = shape.snapshot(node).to_dict()

    assert node.name == "CallableBody"
    assert "CallableBody (CallableBody)" in rendered
    assert "0x" not in rendered
    assert data["nodes"] == [
        {"index": 0, "name": "CallableBody", "function": "CallableBody"}
    ]


def test_explicit_outer_resolution_shows_inner_graph_without_running_dependents():  # CP-088, CP-103
    calls = []

    def inner_body():
        calls.append("inner")
        return 20

    def outer_body():
        calls.append("outer")
        return GraphFuture(inner_body).set_name("inner")

    def dependent_body(value):
        calls.append("dependent")
        return value * 2

    outer = GraphFuture(outer_body).set_name("outer")
    dependent = GraphFuture(dependent_body, outer).set_name("dependent")

    with GraphPool(max_workers=2) as pool:
        assert pool.result(outer) == 20
        assert calls == ["outer", "inner"]
        rendered = dependent.graph()
        assert "inner -> outer [returned]" in rendered
        assert "outer -> dependent [declared]" in rendered
        assert calls == ["outer", "inner"]
