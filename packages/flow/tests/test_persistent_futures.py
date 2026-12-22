"""Persistent node-owned futures, fresh runs, rebuild rules, and gather futures."""

from __future__ import annotations

import gc
import weakref
from types import SimpleNamespace

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.flow._internal.config.context import Context
from sequence_extensions.flow._internal.execution.attempt import AttemptExecution, AttemptState
from sequence_extensions.flow._internal.occurrences import occurrence_of
from sequence_extensions.futures import RecursiveFuture


@node
def _process_leaf():
    return 5


@node
def _process_root():
    return _process_leaf()


def test_runtime_parameter_identities_do_not_retain_payload():
    class Payload:
        pass

    payload = Payload()
    payload_ref = weakref.ref(payload)
    payload_id = id(payload)

    @node
    def leaf(value):
        return None

    node_state = SimpleNamespace(path=("leaf",), _function=leaf)
    state = AttemptState(1, (payload,), {})
    AttemptExecution.run_body(
        None, node_state, state, (payload,), {}, process_worker=False
    )
    del payload, state
    gc.collect()
    assert payload_ref() is None
    assert node_state._runtime_param_value_ids == {payload_id}


def test_each_occurrence_owns_reused_persistent_future_and_identity():
    seen = []

    @node
    def leaf(x):
        ctx = Context.current_context()
        current = Context.current_node()
        seen.append(ctx.pass_obj.future_for(current) is current._future)
        return x * 2

    @node
    def root():
        first = leaf(1)
        return gather([first])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        nodes = list(graph.nodes)
        futures = {item: item._future for item in nodes}
        identities = {item: item.identity_key() for item in nodes}
        assert all(isinstance(item._future, RecursiveFuture) for item in nodes)
        for item in nodes:
            if item._kind == "node":
                function = item._future.function
                assert getattr(function, "__wrapped__", None) is item._function.fn

        leaf_node = graph.find("leaf")
        flow.resolve(graph, leaf_node)
        assert leaf_node._future is futures[leaf_node]
        assert flow.run(graph).result == [2]
        assert flow.run(graph).result == [2]
        assert all(item._future is futures[item] for item in nodes)
        assert {item: item.identity_key() for item in nodes} == identities
    assert seen == [True, True, True]
    assert all(
        isinstance(name, str)
        and isinstance(path, tuple)
        and all(isinstance(part, str) for part in path)
        and isinstance(instance, int)
        for name, path, instance in identities.values()
    )


def test_run_clears_persistent_future_outcome_and_recomputes():
    calls = []

    @node
    def tick():
        calls.append(len(calls) + 1)
        return calls[-1]

    @node
    def campaign():
        return tick()

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign)
        tick_node = graph.find("tick")
        future = tick_node._future
        assert flow.run(graph).result == 1
        assert future.done()
        assert flow.run(graph).result == 2
        assert tick_node._future is future and future.done()
    assert calls == [1, 2]


def test_policy_override_reuses_the_same_future_and_process_stays_put():
    @node
    def leaf():
        return 5

    @node
    def root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        leaf_node = graph.find("leaf")
        initial = leaf_node._future
        assert flow.run(graph).result == 5
        assert leaf_node._future is initial

        flow.override(graph, leaf_node, policy={"retries": 2})
        assert leaf_node._future is initial
        assert leaf_node._future.done() is False
        assert leaf_node._future.policy.retries == 2
        assert flow.run(graph).result == 5
        assert leaf_node._future is initial
        assert occurrence_of(initial) is leaf_node
        assert flow.run(graph).result == 5
        assert leaf_node._future is initial

    with FlowExecutor(process_workers=1, log=None) as flow:
        graph = construct_node(flow, _process_root)
        process_leaf = graph.find("_process_leaf")
        process_initial = process_leaf._future
        assert flow.run(graph).result == 5
        process_future = process_leaf._future
        assert process_future is process_initial
        assert occurrence_of(process_initial) is process_leaf
        assert flow.run(graph).result == 5
        assert process_leaf._future is process_future


def test_gather_is_a_normal_future_backed_node(tmp_path):
    @node
    def leaf(x):
        return x * 2

    @node
    def root():
        first = leaf(1)
        return gather({"pair": (first, leaf(2)), "dup": [first, first]})

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, root)
        plan = flow.export_plan(graph)
        gather_node = next(item for item in graph.nodes if item._kind == "gather")
        future = gather_node._future
        assert isinstance(future, RecursiveFuture)
        assert future.function is AttemptExecution.collect_unwrapped
        entry = next(item for item in plan["nodes"] if item["kind"] == "gather")
        assert entry["name"] == "gather" and entry["params"] == []

        run = flow.run(graph)
        assert gather_node._future is future
        arguments = future.arguments
        assert arguments[0] == gather_node._gather_template
        assert len(arguments) == 1 + len(gather_node._gather_deps)

    assert run.result == {"pair": (2, 4), "dup": [2, 2]}
    records = RunLog.records(run.log)
    assert all(record.get("node") != "gather" for record in records)


def test_gather_returns_future_handle_for_its_occurrence():
    handles = []

    @node
    def leaf(x):
        return x * 2

    @node
    def root():
        handle = gather([leaf(1), leaf(2)])
        assert isinstance(handle, RecursiveFuture)
        handles.append(handle)
        return handle

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        gather_node = next(item for item in graph.nodes if item._kind == "gather")
        assert handles and handles[0] is gather_node._future
        assert occurrence_of(handles[0]) is gather_node
        assert flow.run(graph).result == [2, 4]
