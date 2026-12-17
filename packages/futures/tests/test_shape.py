"""Tests for the off-facade ``shape`` module: declared and runtime graph shape."""

import concurrent.futures

import pytest

from sequence_extensions.futures import CycleError, GraphFuture, GraphPool, shape


def test_shape_declared_graph_reports_postorder_nodes_and_edges():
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


def test_shape_over_multiple_roots_preserves_argument_order():
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda: 2)
    snapshot = shape.snapshot([a, b])
    assert snapshot.roots == (a, b)
    assert snapshot.nodes == (a, b)
    assert snapshot.edges == ()


def test_shape_omits_plain_future_dependencies():
    dep = concurrent.futures.Future()
    dep.set_result(1)
    node = GraphFuture(lambda x: x, dep)
    snapshot = shape.snapshot(node)
    assert snapshot.nodes == (node,)
    assert snapshot.edges == ()
    assert snapshot.dependents == {}


def test_shape_records_returned_graph_futures_after_run():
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


def test_shape_chain_visible_while_inner_future_is_still_pending():
    inner = GraphFuture(lambda: 2)
    outer = GraphFuture(lambda: inner)
    outer._run()
    snapshot = shape.snapshot(outer)
    assert snapshot.nodes == (inner, outer)
    assert [(edge.source, edge.target, edge.kind) for edge in snapshot.edges] == [
        (outer, inner, "returned"),
    ]


def test_shape_of_unrun_graph_has_no_returned_edges():
    inner = GraphFuture(lambda: 2)
    outer = GraphFuture(lambda: inner)
    snapshot = shape.snapshot(outer)
    assert snapshot.roots == (outer,)
    assert snapshot.nodes == (outer,)
    assert snapshot.edges == ()


def test_shape_omits_plain_returned_futures():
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


def test_shape_of_self_returned_future_raises_cycle_error():
    node = GraphFuture(lambda: 1)
    node._returned_future = node
    with pytest.raises(CycleError, match="cycle"):
        shape.snapshot(node)


def test_shape_keeps_facade_surface_unchanged():
    package = pytest.importorskip("sequence_extensions.futures")
    graph_future_module = pytest.importorskip("sequence_extensions.futures.graph_future")
    assert "GraphShape" not in package.__all__
    assert "snapshot" not in package.__all__
    assert "GraphShape" not in graph_future_module.__all__
    assert "snapshot" not in graph_future_module.__all__
