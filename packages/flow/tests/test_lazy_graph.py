"""Lazy node/future interface: calls return handles; graphs expand on resolve/run."""

from __future__ import annotations

from sequence_extensions.flow import FlowExecutor, FlowNode, gather, node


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
    assert isinstance(handle, FlowNode)
    assert handle is not flow()
    assert handle.graph is None
    assert handle.identity_key() == ("flow", ("flow",), 1)
    assert handle.value is None
    assert calls == []

    one = add(1, 2)
    two = add(1, 2)
    assert one is not two
    assert one._future is not two._future
    assert one.identity_key() == two.identity_key() == ("add", ("add",), 1)
    assert calls == []


def test_construct_lazy_root_auto_resolve_false_is_one_node_without_body():
    calls, _add, _scale, _inner, _outer, flow = _example()
    handle = flow()
    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(handle)
    assert graph._root is handle
    assert [node_item.name for node_item in graph.nodes] == ["flow"]
    assert calls == []
    assert handle.value is None


def test_resolve_root_materializes_direct_children_without_leaf_bodies(tmp_path):
    calls, _add, _scale, _inner, _outer, flow = _example()
    handle = flow()
    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(handle)
        flow_executor.resolve(graph, graph._root)
        assert calls == ["flow"]
        names = [node_item.name for node_item in graph.nodes]
        assert names == ["flow", "add", "scale", "outer"]
        assert all(node_item.value is None for node_item in graph.nodes)
        assert graph.find("add").path == ("flow", "add")
        assert graph.find("scale").path == ("flow", "scale")
        assert graph.find("outer").path == ("flow", "outer")
        assert graph._root._return_refs == [graph.find("outer")]
        assert graph.records == []


def test_resolving_lazy_nodes_one_at_a_time_settles_returned_handles():
    calls, _add, _scale, _inner, _outer, flow = _example()
    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(flow())
        flow_executor.resolve(graph, graph._root)

        flow_executor.resolve(graph, graph.find("add"))
        assert graph.find("add").value == 3
        flow_executor.resolve(graph, graph.find("scale"))
        assert graph.find("scale").value == 9

        outer = graph.find("outer")
        flow_executor.resolve(graph, outer)
        assert outer.value is None
        outer_inner = graph.find("inner", path=("flow", "outer", "inner"))
        outer_add = graph.find("add", path=("flow", "outer", "add"))
        assert outer_inner.value is None

        flow_executor.resolve(graph, outer_inner)
        assert outer_inner.value is None
        inner_add = graph.find("add", path=("flow", "outer", "inner", "add"))
        inner_scale = graph.find("scale", path=("flow", "outer", "inner", "scale"))
        assert inner_add.value is None
        flow_executor.resolve(graph, inner_add)
        assert inner_add.value == 10
        flow_executor.resolve(graph, inner_scale)
        assert inner_scale.value == 20
        assert outer_inner.value == 20
        assert outer_add.value is None

        flow_executor.resolve(graph, outer_add)
        assert outer_add.value == 30
        assert outer.value == 30
        assert graph._root.value == 30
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
        flow_executor.resolve(graph)
        assert graph.find("leaf").value == 2
        assert graph._root.value is None
        flow_executor.resolve(graph, graph._root)
        assert graph._root.value == 2
    assert calls.count("leaf") == 1


def test_calls_inside_a_body_are_fresh_occurrences_with_stable_identity():
    @node
    def leaf(x):
        return x

    @node
    def root():
        first = leaf(1)
        second = leaf(1)
        assert first is not second
        assert first.instance == 1 and second.instance == 2
        assert first.path == second.path == ("root", "leaf")
        return gather([first, second])

    with FlowExecutor(log=None) as flow_executor:
        graph = flow_executor.construct(root)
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
