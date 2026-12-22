"""Lazy node/future interface: calls return handles; graphs expand on resolve/run."""

from __future__ import annotations

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, gather, node
from sequence_extensions.flow._internal.occurrences import occurrence_of
from sequence_extensions.futures import RecursiveFuture


@node(retries=0)
def _lazy_process_leaf(x):
    return x * 2


@node(retries=0)
def _lazy_process_root():
    return gather([_lazy_process_leaf(1), _lazy_process_leaf(2)])


def _example():
    calls = []

    @node
    def add(x, y):
        calls.append("add")
        return x + y

    @node
    def scale(x, factor):
        calls.append("scale")
        return x * factor

    @node
    def inner(x):
        calls.append("inner")
        return scale(add(x, 1), 2)

    @node
    def outer(x):
        calls.append("outer")
        return add(inner(x), 10)

    @node(auto_resolve=False)
    def flow():
        calls.append("flow")
        first = add(1, 2)
        scaled = scale(first, 3)
        return outer(scaled)

    return calls, add, scale, inner, outer, flow


def test_node_calls_return_fresh_detached_lazy_handles():
    calls, add, _scale, _inner, _outer, flow = _example()
    handle = flow()
    assert isinstance(handle, RecursiveFuture)
    assert handle is not flow()
    root = occurrence_of(handle)
    assert root.graph is None
    assert root.identity_key() == ("flow", ("flow",), 1)
    assert calls == []

    one = add(1, 2)
    two = add(1, 2)
    assert one is not two
    one_node = occurrence_of(one)
    two_node = occurrence_of(two)
    assert one_node is not two_node
    assert one_node._future is one and two_node._future is two
    assert one_node.identity_key() == two_node.identity_key() == ("add", ("add",), 1)
    assert calls == []


def test_construct_lazy_root_auto_resolve_false_is_one_node_without_body():
    calls, _add, _scale, _inner, _outer, flow = _example()
    handle = flow()
    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(handle)
    assert graph._root is occurrence_of(handle)
    assert graph._root._future is handle
    assert [node_item.name for node_item in graph.nodes] == ["flow"]
    assert calls == []
    assert graph.has_unresolved_nodes is True


def test_lazy_root_returns_detached_handle_and_construct_rejects_bare_node():
    calls, _add, _scale, _inner, _outer, flow = _example()
    with FlowExecutor(log=None) as flow_executor:
        handle = flow_executor.lazy_root(flow)
        assert isinstance(handle, RecursiveFuture)
        assert occurrence_of(handle).graph is None
        assert calls == []
        with pytest.raises(TypeError, match="lazy node handle"):
            flow_executor.construct(flow)


def test_plan_bound_lazy_root_construct_expands():
    @node
    def root(a: int, b: int = 2) -> list:
        return [a, b]

    doc = {
        "schema": "flow-plan/3",
        "parameters": [
            {"name": "a", "type": "int", "required": False, "default": None, "value": 1},
            {"name": "b", "type": "int", "required": False, "default": None, "value": 4},
        ],
        "nodes": [],
        "edges": [],
    }
    with FlowExecutor(log=None) as flow_executor:
        handle = flow_executor.lazy_root(root, plan=doc)
        assert isinstance(handle, RecursiveFuture)
        graph = flow_executor.construct(handle, plan=doc, expand=True)
        assert [item.name for item in graph.nodes] == ["root"]
        assert flow_executor.run(graph).result == [1, 4]


def test_resolve_root_materializes_direct_children_without_leaf_bodies(tmp_path):
    calls, _add, _scale, _inner, _outer, flow = _example()
    handle = flow()
    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(handle)
        snapshot = flow_executor.resolve(graph, graph._root)
        assert calls == ["flow"]
        names = [node_item.name for node_item in graph.nodes]
        assert names == ["flow", "add", "scale", "outer"]
        assert snapshot == {}
        assert graph.find("add").path == ("flow", "add")
        assert graph.find("scale").path == ("flow", "scale")
        assert graph.find("outer").path == ("flow", "outer")
        outer = graph.find("outer")
        assert graph._root._future.returned_dependency is outer._future
        assert outer.dependents == (graph._root,)
        assert graph.records == []


def test_resolving_lazy_nodes_one_at_a_time_settles_returned_handles():
    calls, _add, _scale, _inner, _outer, flow = _example()
    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(flow())
        flow_executor.resolve(graph, graph._root)

        add_node = graph.find("add")
        assert flow_executor.resolve(graph, add_node)[add_node] == 3
        scale_node = graph.find("scale")
        assert flow_executor.resolve(graph, scale_node)[scale_node] == 9

        outer = graph.find("outer")
        snapshot = flow_executor.resolve(graph, outer)
        assert outer not in snapshot
        outer_inner = graph.find("inner", path=("flow", "outer", "inner"))
        outer_add = graph.find("add", path=("flow", "outer", "add"))
        assert outer_inner not in snapshot

        snapshot = flow_executor.resolve(graph, outer_inner)
        assert outer_inner not in snapshot
        inner_add = graph.find("add", path=("flow", "outer", "inner", "add"))
        inner_scale = graph.find("scale", path=("flow", "outer", "inner", "scale"))
        assert inner_add not in snapshot
        snapshot = flow_executor.resolve(graph, inner_add)
        assert snapshot[inner_add] == 10
        snapshot = flow_executor.resolve(graph, inner_scale)
        assert snapshot[inner_scale] == 20
        assert snapshot[outer_inner] == 20
        assert outer_add not in snapshot

        snapshot = flow_executor.resolve(graph, outer_add)
        assert snapshot[outer_add] == 30
        assert snapshot[outer] == 30
        assert snapshot[graph._root] == 30
        assert graph.has_unresolved_nodes is False
        assert "flow" in calls and "outer" in calls and "inner" in calls


def test_run_on_lazy_root_expands_evaluates_and_returns_final_result(tmp_path):
    calls, _add, _scale, _inner, _outer, flow = _example()
    with FlowExecutor(max_workers=2, log=tmp_path) as flow_executor:
        graph = flow_executor.construct(flow())
        assert [node_item.name for node_item in graph.nodes] == ["flow"]
        run = flow_executor.run(graph)
    assert run.status == "ok"
    assert run.result == 30
    assert calls.count("flow") >= 1
    assert {record.get("node") for record in graph.records if record["record"] == "node"} >= {
        "flow",
        "add",
        "scale",
        "outer",
        "inner",
    }


def test_auto_resolve_true_expands_construct_and_resolves_frontier():
    calls = []

    @node(auto_resolve=True)
    def leaf(x):
        calls.append("leaf")
        return x + 1

    @node(auto_resolve=True)
    def root():
        calls.append("root")
        return leaf(1)

    handle = root()
    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(handle)
        assert [node_item.name for node_item in graph.nodes] == ["root", "leaf"]
        assert calls == ["root"]
        snapshot = flow_executor.resolve(graph)
        assert snapshot[graph.find("leaf")] == 2
        assert snapshot[graph._root] == 2
        snapshot = flow_executor.resolve(graph, graph._root)
        assert snapshot[graph._root] == 2
    assert calls.count("leaf") == 1


def test_calls_inside_a_body_are_fresh_occurrences_with_stable_identity():
    @node
    def leaf(x):
        return x

    @node
    def root():
        first = leaf(1)
        second = leaf(1)
        assert isinstance(first, RecursiveFuture) and isinstance(second, RecursiveFuture)
        assert first is not second
        first_node = occurrence_of(first)
        second_node = occurrence_of(second)
        assert first_node is not second_node
        assert first_node.instance == 1 and second_node.instance == 2
        assert first_node.path == second_node.path == ("root", "leaf")
        assert first_node._future is first and second_node._future is second
        return gather([first, second])

    with FlowExecutor(log=None) as flow_executor:
        graph = construct_node(flow_executor, root)
        identities = {
            node_item.identity_key() for node_item in graph.nodes if node_item.name == "leaf"
        }
        assert flow_executor.run(graph).result == [1, 1]
        assert {
            node_item.identity_key() for node_item in graph.nodes if node_item.name == "leaf"
        } == identities


def test_lazy_root_gather_and_process_paths_still_work(tmp_path):
    @node
    def leaf(x):
        return x * 2

    @node
    def root():
        return gather([leaf(1), leaf(2)])

    with FlowExecutor(max_workers=2, log=None) as flow_executor:
        graph = flow_executor.construct(root())
        assert [node_item.name for node_item in graph.nodes] == ["root"]
        assert flow_executor.run(graph).result == [2, 4]

    with FlowExecutor(process_workers=1, log=tmp_path) as flow_executor:
        graph = flow_executor.construct(_lazy_process_root())
        assert [node_item.name for node_item in graph.nodes] == ["_lazy_process_root"]
        assert flow_executor.run(graph).result == [2, 4]
