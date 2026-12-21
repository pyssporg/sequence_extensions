"""Graph-surface behavior: traversal, shape, validation, failure origin."""

import concurrent.futures
import threading

import pytest

from sequence_extensions.futures import (
    CycleError,
    Edge,
    RecursiveFuture,
    RecursiveGraph,
    RecursivePool,
    iter_postorder,
    snapshot,
    validate,
)


class _PlainNode:
    def __init__(self, name, deps=()):
        self.name = name
        self.deps = tuple(deps)

    def __repr__(self):
        return self.name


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
    # CP-105, CP-101
    started = threading.Event()
    release = threading.Event()

    def slow():
        started.set()
        release.wait(5)
        return 1

    direct = RecursiveFuture(slow).set_name("direct")

    def target():
        try:
            direct.run()
        except concurrent.futures.CancelledError:
            pass

    worker = threading.Thread(target=target)
    worker.start()
    try:
        assert started.wait(2)
        assert direct.cancel() is True
    finally:
        release.set()
    worker.join(2)
    assert direct.cancelled() and direct.done()
    assert RecursiveGraph(direct).failure_origin(direct) is None

    error = ValueError("cause")

    def bad():
        raise error

    failed = RecursiveFuture(bad).set_name("failed")
    dependent = RecursiveFuture(lambda value: value, failed).set_name("dependent")
    with RecursivePool(2) as pool:
        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(dependent, timeout=2)
    origin = RecursiveGraph(dependent).failure_origin(dependent)
    assert origin is not None and origin.step is failed and origin.error is error
    assert dependent.clear_state() is dependent
    assert not dependent.done() and not dependent.cancelled()
    assert RecursiveGraph(dependent).failure_origin(dependent) is None
    with pytest.raises(RuntimeError):
        dependent.result()
    with pytest.raises(RuntimeError):
        dependent.exception()


def test_failure_origin_reports_no_origin_for_unrelated_node():
    # CP-105
    node = RecursiveFuture(lambda: 1)
    assert RecursiveGraph(node).failure_origin(node) is None


def test_failure_origin_reports_failed_step_itself():
    # CP-105
    error = ValueError("failed")
    release = threading.Event()

    def bad():
        release.wait(2)
        raise error

    failed = RecursiveFuture(bad).set_name("failed")
    dependent = RecursiveFuture(lambda value: value, failed).set_name("dependent")
    with RecursivePool(2) as pool:
        evaluation = pool.submit(dependent)
        with pytest.raises(ValueError) as raised:
            failed.result(timeout=2)
        assert raised.value is error
        release.set()
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=2)
    origin = RecursiveGraph(failed).failure_origin(failed)
    assert origin is not None and origin.step is failed and origin.error is error
    assert dependent.cancelled()
    dependent_origin = RecursiveGraph(dependent).failure_origin(dependent)
    assert dependent_origin is not None and dependent_origin.step is failed
    assert failed.clear_state() is failed
    assert failed.failure_origin is None
    ok = RecursiveFuture(lambda: 1)
    assert ok.run() == 1
    assert ok.failure_origin is None
    direct_error = RuntimeError("direct")

    def direct_bad():
        raise direct_error

    direct = RecursiveFuture(direct_bad).set_name("direct")
    with pytest.raises(RuntimeError, match="direct"):
        direct.run()
    direct_origin = direct.failure_origin
    assert direct_origin is not None
    assert direct_origin.step is direct and direct_origin.error is direct_error


def test_graph_supports_arbitrary_nodes_through_all_views():
    # CP-102, CP-098, CP-088
    leaf = _PlainNode("leaf")
    mid = _PlainNode("mid", (leaf,))
    root = _PlainNode("root", (mid,))
    def lookup(node):
        return node.deps

    graph = RecursiveGraph(root, dependencies=lookup)
    assert list(graph) == [leaf, mid, root]
    assert graph.nodes() == (leaf, mid, root)
    assert graph.dependency_graph() == {leaf: (), mid: (leaf,), root: (mid,)}
    assert validate(root, lookup) is None
    assert graph.validate() is graph
    shape = graph.shape()
    assert shape.roots == (root,)
    assert shape.nodes == (leaf, mid, root)
    assert shape.edges == (
        Edge(mid, leaf, "declared"),
        Edge(root, mid, "declared"),
    )
    assert shape.dependents[leaf] == (mid,)
    assert shape.dependents[mid] == (root,)
    assert graph.render() == (
        "nodes:\n"
        "  [0] leaf (_PlainNode)\n"
        "  [1] mid (_PlainNode)\n"
        "  [2] root (_PlainNode) [root]\n"
        "edges:\n"
        "  leaf -> mid [declared]\n"
        "  mid -> root [declared]"
    )
    assert graph.to_dict() == {
        "roots": [2],
        "nodes": [
            {"index": 0, "name": "leaf", "function": "_PlainNode"},
            {"index": 1, "name": "mid", "function": "_PlainNode"},
            {"index": 2, "name": "root", "function": "_PlainNode"},
        ],
        "edges": [
            {"source": 0, "target": 1, "kind": "declared"},
            {"source": 1, "target": 2, "kind": "declared"},
        ],
    }


def test_custom_lookup_graph_still_includes_future_returned_edges():
    # CP-088, CP-102
    inner = RecursiveFuture(lambda: 1).set_name("inner")
    outer = RecursiveFuture(lambda: inner).set_name("outer")
    outer.run()
    holder = _PlainNode("holder", (outer,))

    def lookup(node):
        if isinstance(node, RecursiveFuture):
            return node.declared_dependencies
        return node.deps

    graph = RecursiveGraph(holder, dependencies=lookup)
    assert list(graph) == [outer, holder]
    shape = graph.shape()
    assert shape.nodes == (inner, outer, holder)
    assert Edge(outer, inner, "returned") in shape.edges
    assert Edge(holder, outer, "declared") in shape.edges
    assert shape.dependents[inner] == (outer,)
    assert shape.dependents[outer] == (holder,)
    assert "inner -> outer [returned]" in graph.render()
    data = graph.to_dict()
    assert any(edge["kind"] == "returned" for edge in data["edges"])


def test_iter_postorder_handles_deep_chain_without_recursion_error():
    # CP-102
    previous = _PlainNode("n0")
    for index in range(1, 1500):
        previous = _PlainNode(f"n{index}", (previous,))
    order = list(iter_postorder([previous], lambda node: node.deps))
    assert len(order) == 1500
    assert order[0].name == "n0"
    assert order[-1] is previous
