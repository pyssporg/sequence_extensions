"""FlowGraph/FlowNode public members."""

from __future__ import annotations

import threading

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, FlowGraph, gather, node
from sequence_extensions.flow._internal.config.context import Context
from sequence_extensions.flow._internal.graph import FlowNode, GraphNodes
from sequence_extensions.flow._internal.occurrences import occurrence_of
from sequence_extensions.flow._internal.params import ParamSpec
from sequence_extensions.flow._internal.planning.resolution import NodeResolver
from sequence_extensions.futures import CycleError


def _run_bounded(fn, timeout=3):
    outcome = {}

    def target():
        try:
            outcome["value"] = fn()
        except BaseException as exc:
            outcome["error"] = exc

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(timeout)
    assert not thread.is_alive(), "operation did not finish within the bound"
    if "error" in outcome:
        raise outcome["error"]
    return outcome.get("value")


def test_cyclic_list_result_does_not_hang_graph_construction():
    @node
    def cyclic():
        items = []
        items.append(items)
        return items

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, cyclic)
    assert graph._root.name == "cyclic"


def test_construct_rejects_cyclic_declared_graph_before_execution():
    ran = []

    @node
    def child(x):
        ran.append("child")
        return x

    @node
    def root():
        current = Context.current_context().graph._root
        submitted = child(current)
        current._specs.append(
            ParamSpec(
                "loop",
                "object",
                False,
                None,
                False,
                value=None,
                has_value=False,
                dependency=submitted,
                settable=False,
                read_only=True,
            )
        )
        return submitted

    with FlowExecutor(log=None) as flow:
        with pytest.raises(CycleError):
            construct_node(flow, root)
    assert ran == []


def test_run_and_resolve_reject_cyclic_declared_graph_before_execution():
    ran = []

    @node
    def first(x):
        ran.append("first")
        return x

    @node
    def second(y):
        ran.append("second")
        return y

    root = FlowNode(
        None,
        name="first",
        path=("first",),
        instance=1,
        function=first,
        specs=[ParamSpec("x", "object", False, None, False, has_value=False)],
    )
    other = FlowNode(
        None,
        name="second",
        path=("second",),
        instance=1,
        function=second,
        specs=[
            ParamSpec(
                "y",
                "object",
                False,
                None,
                False,
                has_value=False,
                dependency=root,
            )
        ],
    )
    root._specs[0].dependency = other
    graph = FlowGraph(root)
    root.graph = graph
    other.graph = graph
    graph.add_node(other)

    with FlowExecutor(log=None) as flow:
        with pytest.raises(CycleError):
            flow.run(graph)
        with pytest.raises(CycleError):
            flow.resolve(graph)
    assert ran == []


def test_graph_find_params_dependents_has_unresolved_nodes_blocked_frontier():
    @node
    def leaf(x, y=2):
        return x * y

    @node
    def root():
        return gather([leaf(1), leaf(2)])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        with pytest.raises(ValueError, match="unknown node"):
            graph.find("missing")
        with pytest.raises(ValueError, match="unknown node"):
            graph.find("leaf", path=("root", "elsewhere"))
        with pytest.raises(ValueError, match="ambiguous"):
            graph.find("leaf")

        first = graph.find("leaf", instance=1)
        assert first.params == {"x": 1, "y": 2}
        assert {dependent.name for dependent in first.dependents} == {"gather"}
        assert FlowNode(None, name="solo", path=("solo",), instance=1).dependents == ()

        with pytest.raises(ValueError, match="auto_resolve"):
            first.auto_resolve = "yes"

        assert graph.has_unresolved_nodes is True
        blocked = graph.blocked_frontier
        assert any(node.name == "gather" and missing for node, missing in blocked)
        assert all(node.name != "leaf" for node, _missing in blocked)

        run = flow.run(graph)
        assert run.result == [2, 4]
        assert graph.has_unresolved_nodes is False
        assert graph.blocked_frontier == []


def test_dependents_use_public_declared_and_returned_edges_in_graph_order():
    @node
    def leaf():
        return 1

    @node
    def combine(value):
        return value + 1

    @node
    def root():
        shared = leaf()
        return gather([combine(shared), combine(shared), shared])

    with FlowExecutor(log=None) as flow:
        graph = flow.construct(root())
        run = flow.run(graph)

    assert run.result == [2, 2, 1]
    root_node = graph._root
    leaf_node = graph.find("leaf")
    gather_node = graph.find("gather")
    combines = tuple(node for node in graph.nodes if node.name == "combine")
    assert root_node._future.returned_dependency is gather_node._future
    assert gather_node.dependents == (root_node,)
    assert leaf_node.dependents == (*combines, gather_node)
    assert not hasattr(root_node, "_return_refs")
    assert not hasattr(GraphNodes, "flatten_nodes")


def test_construct_expand_exposes_returned_dependents_before_and_after_run():
    @node
    def leaf():
        return 1

    @node
    def root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        leaf_node = graph.find("leaf")
        assert leaf_node.dependents == (graph._root,)
        assert graph._root._construct_return_refs == (leaf_node,)
        assert graph._root._future.returned_dependency is None
        assert not graph._root._future.done()
        assert all(node._active_pass is None for node in graph.nodes)

        assert flow.run(graph).result == 1
        assert leaf_node.dependents == (graph._root,)
        assert graph._root._future.returned_dependency is leaf_node._future


def test_invalidation_discards_construction_returned_snapshot():
    choice = "first"

    @node
    def first():
        return "first"

    @node
    def second():
        return "second"

    @node
    def root():
        return first() if choice == "first" else second()

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        root_node = graph._root
        first_node = graph.find("first")
        assert first_node.dependents == (root_node,)

        choice = "second"
        assert flow.run(graph).result == "second"
        second_node = graph.find("second")
        assert first_node.dependents == ()
        assert second_node.dependents == (root_node,)

        flow.override(graph, root_node, policy={"retries": 1})
        assert not root_node._future.done()
        assert first_node.dependents == ()
        assert second_node.dependents == (root_node,)


def test_construct_expand_passes_pending_plain_future_to_raw_body():
    from concurrent.futures import Future

    calls = []

    @node
    def root(value):
        calls.append(value)
        return value

    pending = Future()
    with FlowExecutor(max_workers=1, log=None) as flow:
        graph = construct_node(flow, root, pending)
        assert calls == [pending]
        pending.set_result(9)
        assert flow.run(graph).result == 9

    assert calls == [pending, 9]


def test_construct_expand_propagates_base_exception_unchanged():
    class ConstructionSignal(BaseException):
        pass

    error = ConstructionSignal("stop")

    @node
    def root():
        raise error

    with FlowExecutor(log=None) as flow:
        with pytest.raises(ConstructionSignal) as excinfo:
            construct_node(flow, root)
    assert excinfo.value is error


def test_bare_result_container_is_opaque_and_creates_no_dependent_edge():
    calls = []

    @node
    def leaf():
        calls.append("leaf")
        return 1

    @node
    def root():
        return [leaf()]

    with FlowExecutor(log=None) as flow:
        graph = flow.construct(root())
        run = flow.run(graph)

    leaf_node = graph.find("leaf")
    assert calls == []
    assert run.result == [leaf_node._future]
    assert graph._root._future.returned_dependency is None
    assert leaf_node.dependents == ()
    assert GraphNodes.outcome(graph._root).value == run.result


def test_result_outside_body_resolution_and_guard_message():
    @node
    def leaf(x):
        return x * 2

    @node
    def root():
        submitted = leaf(3)
        try:
            submitted.result()
        except RuntimeError as exc:
            root_guard_message["message"] = str(exc)
        return submitted

    root_guard_message = {}
    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        assert "incomplete future inside a node body" in root_guard_message["message"]
        leaf_node = graph.find("leaf")

        flow.enable_auto_resolve(graph, graph.find("leaf"))
        snapshot = flow.resolve(graph)
        assert snapshot[leaf_node] == 6

        run = flow.run(graph)
        assert run.result == 6


def test_execution_call_resolves_variadic_keyword_and_future_kwargs():
    @node
    def leaf(x):
        return x * 2

    @node
    def variadic(*items):
        return items

    @node
    def named(value):
        return value + 1

    @node
    def kw(**extra):
        return extra

    @node
    def root(n):
        return gather(
            [
                variadic(1, leaf(n)),
                named(value=leaf(n)),
                kw(a=leaf(n), b=3),
            ]
        )

    with FlowExecutor(log=None) as flow:
        run = flow.run(construct_node(flow, root, 5))
    assert run.result == [(1, 10), 11, {"a": 10, "b": 3}]


def test_construct_tolerates_bad_binding_and_records_no_runtime_args():
    @node
    def leaf(x):
        return x

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, leaf, unexpected=1)
    assert graph.find("leaf").params == {"x": None}


def test_plan_missing_node_param_and_read_only_value_refusal():
    @node
    def leaf(x, y=2):
        return x * y

    @node
    def root():
        return leaf(3)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        plan = flow.export_plan(graph)
        entry = next(n for n in plan["nodes"] if n["name"] == "leaf")
        entry["params"] = [p for p in entry["params"] if p["name"] != "y"]
        loaded = construct_node(flow, root, plan=plan)
        assert flow.run(loaded).result == 6

        plan_values = flow.export_plan(graph, values=True)
        entry = next(n for n in plan_values["nodes"] if n["name"] == "leaf")
        x_param = next(p for p in entry["params"] if p["name"] == "x")
        assert x_param["read_only"] is True
        x_param["value"] = 9
        with pytest.raises(ValueError, match="read-only"):
            NodeResolver.apply_plan_entry(graph.find("leaf"), entry)


def test_construct_plan_read_only_override_refused_before_run():
    @node
    def leaf(x, y=2):
        return x * y

    @node
    def root():
        return leaf(3)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        plan_values = flow.export_plan(graph, values=True)
        entry = next(n for n in plan_values["nodes"] if n["name"] == "leaf")
        x_param = next(p for p in entry["params"] if p["name"] == "x")
        assert x_param["read_only"] is True
        x_param["value"] = 9
        with pytest.raises(ValueError, match="read-only"):
            construct_node(flow, root, plan=plan_values)


def test_override_target_forms_reject_foreign_ambiguous_and_bad_targets():
    @node
    def leaf(x=1):
        return x

    @node
    def root():
        return leaf()

    @node
    def pair_root():
        return gather([leaf(), leaf()])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        other = construct_node(flow, pair_root)
        target = flow.enable_auto_resolve(graph, graph.find("leaf"))
        assert target is graph.find("leaf") and target.auto_resolve is True

        with pytest.raises(TypeError, match="unsupported node target"):
            flow.enable_auto_resolve(other, leaf)
        with pytest.raises(ValueError, match="does not belong"):
            flow.override(graph, other.find("leaf", instance=1), params={"x": 2})
        with pytest.raises(ValueError, match="does not belong"):
            flow.override(
                graph, other.find("leaf", instance=1)._future, params={"x": 2}
            )
        with pytest.raises(TypeError, match="unsupported node target"):
            flow.override(graph, 123)


def test_handle_lookup_and_executor_operations_accept_future_handles():
    @node
    def leaf(x=1):
        return x

    @node
    def root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        handle = root()
        graph = flow.construct(handle)
        assert graph._root is occurrence_of(handle)
        assert graph._root._future is handle
        flow.resolve(graph, graph._root)
        leaf_node = graph.find("leaf")
        leaf_handle = leaf_node._future
        assert occurrence_of(leaf_handle) is leaf_node
        assert graph.find(leaf_handle) is leaf_node
        assert graph.lookup_target_node(leaf_handle) is leaf_node
        assert flow.enable_auto_resolve(graph, leaf_handle) is leaf_node
        flow.override(graph, leaf_handle, params={"x": 5})
        assert leaf_node.params == {"x": 5}
        snapshot = flow.resolve(graph, leaf_handle)
        assert snapshot[leaf_node] == 5
        flow.reset_overrides(graph, leaf_handle)
        assert leaf_node.params == {"x": 1}
        assert flow.run(graph).result == 1


def test_override_invalidates_diamond_dependents_once():
    @node
    def leaf(x=1):
        return x

    @node
    def step(v):
        return v + 1

    @node
    def join(a, b):
        return a + b

    @node
    def root():
        base = leaf()
        left = step(base)
        right = step(base)
        return join(left, right)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        flow.override(graph, graph.find("leaf"), params={"x": 5})
        assert graph.find("leaf").params == {"x": 5}
        assert flow.run(graph).result == 12


def test_resolve_explicit_target_closes_prerequisite_chain_without_hang(tmp_path):
    calls = []

    @node
    def leaf(x):
        calls.append("leaf")
        return x * 2

    @node
    def middle(value):
        calls.append("middle")
        return value + 1

    @node
    def root(value):
        calls.append("root")
        return value + 10

    @node
    def campaign():
        return root(middle(leaf(2)))

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, campaign)
        snapshot = _run_bounded(lambda: flow.resolve(graph, graph.find("root")))
        assert calls == ["leaf", "middle", "root"]
        leaf_node = graph.find("leaf")
        middle_node = graph.find("middle")
        root_node = graph.find("root")
        assert (snapshot[leaf_node], leaf_node in snapshot) == (4, True)
        assert (snapshot[middle_node], middle_node in snapshot) == (5, True)
        assert (snapshot[root_node], root_node in snapshot) == (15, True)
        assert graph.find("campaign") not in snapshot
        assert graph.has_unresolved_nodes is True
        assert graph.records == []
    assert list(tmp_path.iterdir()) == []


def test_resolve_auto_resolve_root_closes_prerequisite_chain(tmp_path):
    calls = []

    @node
    def leaf(x):
        calls.append("leaf")
        return x + 1

    @node
    def middle(value):
        calls.append("middle")
        return value * 2

    @node
    def root(value):
        calls.append("root")
        return value + 3

    @node
    def campaign():
        return root(middle(leaf(1)))

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, campaign)
        flow.enable_auto_resolve(graph, graph.find("root"))
        snapshot = _run_bounded(lambda: flow.resolve(graph))
        assert calls == ["leaf", "middle", "root"]
        assert snapshot[graph.find("leaf")] == 2
        assert snapshot[graph.find("middle")] == 4
        root_node = graph.find("root")
        assert snapshot[root_node] == 7
        assert graph.records == []
    assert list(tmp_path.iterdir()) == []


def test_resolve_explicit_prerequisite_leaves_dependent_unresolved_then_resolves_it(tmp_path):
    calls = []

    @node
    def leaf(x):
        calls.append("leaf")
        return x * 2

    @node
    def middle(value):
        calls.append("middle")
        return value + 1

    @node
    def root(value):
        calls.append("root")
        return value + 10

    @node
    def campaign():
        return root(middle(leaf(2)))

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, campaign)
        snapshot = _run_bounded(lambda: flow.resolve(graph, graph.find("middle")))
        assert calls == ["leaf", "middle"]
        assert snapshot[graph.find("leaf")] == 4
        assert snapshot[graph.find("middle")] == 5
        root_node = graph.find("root")
        assert root_node not in snapshot
        assert graph.has_unresolved_nodes is True
        snapshot = _run_bounded(lambda: flow.resolve(graph, root_node))
        assert calls == ["leaf", "middle", "root"]
        assert snapshot[root_node] == 15
        assert graph.records == []
    assert list(tmp_path.iterdir()) == []
