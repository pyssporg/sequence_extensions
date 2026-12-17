"""Finalize cause resolution: gather dependencies, futures, and process children."""

from __future__ import annotations

import concurrent.futures
from types import SimpleNamespace

import pytest

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.flow._internal.execution.finalize import Finalize
from sequence_extensions.flow._internal.execution.process import ChildFailure, ChildResult


def test_failed_gather_dependency_cause_reaches_dependent_skip(tmp_path):
    @node
    def boom():
        raise ValueError("upstream failed")

    @node
    def leaf(x):
        return x

    @node
    def root():
        return leaf.submit(gather([boom.submit()]))

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(ValueError, match="upstream failed"):
            flow.run(flow.construct(root))
    records = RunLog.records(next(tmp_path.glob("*.jsonl")))
    skipped = next(r for r in records if r.get("node") == "leaf")
    assert skipped["status"] == "skipped"
    assert skipped["reason"] == "dependency failed"
    assert skipped["error"]["message"] == "upstream failed"


def test_dependency_error_for_node_walks_gathers_and_dedupes_dependents():
    @node
    def boom():
        raise ValueError("upstream")

    @node
    def join(a, b):
        return a, b

    @node
    def root():
        first = boom.submit()
        return join.submit(gather([first]), gather([first]))

    with FlowExecutor(log=None) as flow:
        graph = flow.construct(root)
        join_node = graph.find("join")
        boom_node = graph.find("boom")
        pass_ = SimpleNamespace(final_errors={}, futures={})
        assert Finalize.dependency_error_for_node(join_node, pass_) is None

        error = ValueError("cause")
        assert (
            Finalize.dependency_error_for_node(
                join_node, SimpleNamespace(final_errors={boom_node: error}, futures={})
            )
            is error
        )


def test_dependency_error_for_node_reads_future_states_and_node_errors():
    @node
    def boom():
        raise ValueError("upstream")

    @node
    def leaf(x):
        return x

    @node
    def root():
        return leaf.submit(boom.submit())

    with FlowExecutor(log=None) as flow:
        graph = flow.construct(root)
        leaf_node = graph.find("leaf")
        boom_node = graph.find("boom")

        cancelled = concurrent.futures.Future()
        assert cancelled.cancel()
        pass_ = SimpleNamespace(
            final_errors={}, futures={boom_node: SimpleNamespace(future=cancelled)}
        )
        assert Finalize.dependency_error_for_node(leaf_node, pass_) is None

        pending = concurrent.futures.Future()
        pass_ = SimpleNamespace(
            final_errors={}, futures={boom_node: SimpleNamespace(future=pending)}
        )
        assert Finalize.dependency_error_for_node(leaf_node, pass_) is None

        failed = concurrent.futures.Future()
        failure = ValueError("future failure")
        failed.set_exception(failure)
        pass_ = SimpleNamespace(
            final_errors={}, futures={boom_node: SimpleNamespace(future=failed)}
        )
        assert Finalize.dependency_error_for_node(leaf_node, pass_) is failure

        child_error = ValueError("child failure")
        child_failed = concurrent.futures.Future()
        child_failed.set_exception(ChildFailure(child_error, [], {}))
        pass_ = SimpleNamespace(
            final_errors={}, futures={boom_node: SimpleNamespace(future=child_failed)}
        )
        assert Finalize.dependency_error_for_node(leaf_node, pass_) is child_error

        boom_node._error = RuntimeError("direct error")
        pass_ = SimpleNamespace(final_errors={}, futures={})
        assert isinstance(Finalize.dependency_error_for_node(leaf_node, pass_), RuntimeError)

        boom_node._error = None
        boom_node._has_value = False
        pass_ = SimpleNamespace(final_errors={}, futures={})
        assert Finalize.dependency_error_for_node(leaf_node, pass_) is None


def test_finalize_pending_without_state_accepts_only_child_results():
    @node
    def leaf():
        return 1

    @node
    def root():
        return leaf.submit()

    with FlowExecutor(log=None) as flow:
        node_leaf = flow.construct(root).find("leaf")

    group1 = SimpleNamespace(
        pending=SimpleNamespace(state=None, attempt=1),
        entries=[],
    )
    inner_pending = concurrent.futures.Future()
    Finalize.finalize_pending(None, None, inner_pending, group1)
    assert group1.entries == []

    group2 = SimpleNamespace(
        pending=SimpleNamespace(state=None, attempt=1),
        entries=[],
    )
    inner_plain = concurrent.futures.Future()
    inner_plain.set_result(5)
    Finalize.finalize_pending(None, None, inner_plain, group2)
    assert group2.entries == []

    group3 = SimpleNamespace(
        pending=SimpleNamespace(state=None, attempt=2),
        entries=[],
    )
    inner_child = concurrent.futures.Future()
    inner_child.set_result(
        ChildResult(
            value=7,
            records=[{"record": "node", "node": "leaf", "attempt": 1, "status": "ok"}],
            draft={"record": "node", "node": "leaf", "attempt": 0, "status": "ok"},
        )
    )
    Finalize.finalize_pending(node_leaf, None, inner_child, group3)
    assert [entry["attempt"] for entry in group3.entries] == [1, 2]
