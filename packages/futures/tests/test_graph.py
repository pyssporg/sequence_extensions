"""Graph-surface behavior: traversal, shape, validation, failure origin."""

import concurrent.futures

import pytest

from sequence_extensions.futures import (
    CycleError,
    Edge,
    RecursiveFuture,
    RecursiveGraph,
    RecursivePool,
    snapshot,
    validate,
)


def test_iterate_nodes_postorder_once_with_shared_node():
    # CP-102
    shared = RecursiveFuture(lambda: 1).set_name("shared")
    left = RecursiveFuture(lambda x: x, shared).set_name("left")
    right = RecursiveFuture(lambda x: x, shared).set_name("right")
    root = RecursiveFuture(lambda a, b: a + b, left, right).set_name("root")
    graph = RecursiveGraph(root)
    assert [node.name for node in graph] == ["shared", "left", "right", "root"]


def test_iteration_does_not_execute_or_mutate():
    # CP-102
    calls = []
    node = RecursiveFuture(lambda: calls.append(1) or 1)
    list(RecursiveGraph(node).iter_nodes())
    assert calls == []
    assert not node.done()


def test_retrieve_graph_information_from_node():
    # CP-103
    root = RecursiveFuture(lambda x: x, RecursiveFuture(lambda: 1)).set_name("root")
    graph = RecursiveGraph(root)
    assert graph.roots == (root,)
    assert graph.nodes()[-1] is root
    assert graph.dependency_graph()[root] == (root.declared_dependencies[0],)


def test_validate_rejects_declared_cycle():
    # CP-098
    def identity(x):
        return x

    a = RecursiveFuture(identity, None).set_name("a")
    b = RecursiveFuture(identity, a).set_name("b")
    a.override_arguments(b)
    with pytest.raises(CycleError):
        validate(a)
    with pytest.raises(CycleError):
        RecursiveGraph(a).validate()


def test_validate_accepts_acyclic_and_generic_lookup():
    # CP-098
    a = RecursiveFuture(lambda: 1)
    b = RecursiveFuture(lambda x: x, a)
    assert validate(b) is None
    nodes = {"a": [], "b": ["a"]}
    assert validate(["b"], lambda key: nodes[key]) is None
    nodes2 = {"a": ["b"], "b": ["a"]}
    with pytest.raises(CycleError):
        validate("a", lambda key: nodes2[key])


def test_shape_snapshot_edges_dependents_and_rendering():
    # CP-088
    a = RecursiveFuture(lambda: 1).set_name("dup")
    b = RecursiveFuture(lambda: 2).set_name("dup")
    root = RecursiveFuture(lambda x, y: x + y, a, b).set_name("root")
    shape = snapshot(root)
    assert shape.roots == (root,)
    assert [edge.kind for edge in shape.edges] == ["declared", "declared"]
    assert shape.dependents[a] == (root,)
    rendered = shape.render()
    assert "[root]" in rendered
    assert "dup#0 -> " in rendered
    data = shape.to_dict()
    assert data["roots"] == [2]
    assert len(data["nodes"]) == 3
    assert data["edges"][0]["kind"] == "declared"


def test_shape_includes_recorded_returned_edge_only_after_run():
    # CP-088
    inner = RecursiveFuture(lambda: 3).set_name("inner")
    outer = RecursiveFuture(lambda: inner).set_name("outer")
    assert all(edge.kind != "returned" for edge in snapshot(outer).edges)
    outer.run()
    shape = snapshot(outer)
    assert Edge(outer, inner, "returned") in shape.edges
    assert shape.dependents[inner] == (outer,)


def test_failure_origin_traces_through_cancelled_intermediate():
    # CP-105
    def bad():
        raise ValueError("root cause")

    failed = RecursiveFuture(bad).set_name("failed")
    middle = RecursiveFuture(lambda x: x, failed).set_name("middle")
    cancelled = RecursiveFuture(lambda x: x, middle).set_name("cancelled")
    with RecursivePool(2) as pool:
        evaluation = pool.submit(cancelled)
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=2)
    origin = RecursiveGraph(cancelled).failure_origin(cancelled)
    assert origin is not None
    assert origin.step is failed
    assert isinstance(origin.error, ValueError)


def test_failure_origin_is_absent_for_direct_cancellation_and_after_clear():
    # CP-105
    node = RecursiveFuture(lambda: 1)
    node.cancel()
    assert RecursiveGraph(node).failure_origin(node) is None
    node.clear_state()
    assert RecursiveGraph(node).failure_origin(node) is None


def test_failure_origin_reports_no_origin_for_unrelated_node():
    # CP-105
    node = RecursiveFuture(lambda: 1)
    assert RecursiveGraph(node).failure_origin(node) is None
