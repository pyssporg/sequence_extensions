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

        def pass_with_completion(completion):
            return SimpleNamespace(
                final_errors={},
                futures={boom_node: object()},
                completion_for=lambda node: completion if node is boom_node else None,
            )

        cancelled = concurrent.futures.Future()
        assert cancelled.cancel()
        assert (
            Finalize.dependency_error_for_node(leaf_node, pass_with_completion(cancelled))
            is None
        )

        pending = concurrent.futures.Future()
        assert (
            Finalize.dependency_error_for_node(leaf_node, pass_with_completion(pending))
            is None
        )

        failed = concurrent.futures.Future()
        failure = ValueError("future failure")
        failed.set_exception(failure)
        assert (
            Finalize.dependency_error_for_node(leaf_node, pass_with_completion(failed))
            is failure
        )

        child_error = ValueError("child failure")
        child_failed = concurrent.futures.Future()
        child_failed.set_exception(ChildFailure(child_error, [], {}))
        assert (
            Finalize.dependency_error_for_node(leaf_node, pass_with_completion(child_failed))
            is child_error
        )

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


def test_returned_node_failure_cause_reaches_parent_record(tmp_path):
    @node
    def boom():
        raise ValueError("returned failed")

    @node
    def composite():
        return boom.submit()

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(ValueError, match="returned failed"):
            flow.run(flow.construct(composite))
    records = RunLog.records(next(tmp_path.glob("*.jsonl")))
    by_name = {r["node"]: r for r in records if r.get("record") == "node"}
    expected = {"type": "ValueError", "message": "returned failed"}
    assert by_name["boom"]["status"] == "error"
    assert by_name["boom"]["error"] == expected
    assert by_name["composite"]["status"] == "error"
    assert by_name["composite"]["error"] == expected
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "error"
    assert records[-1]["error"] == expected
    assert records[-1]["failed_nodes"] == [["composite", "boom"]]


def test_returned_dependency_error_reads_ref_completion_exception():
    @node
    def leaf():
        return 1

    @node
    def root():
        return leaf.submit()

    with FlowExecutor(log=None) as flow:
        leaf_node = flow.construct(root).find("leaf")
    holder = SimpleNamespace(_return_refs=[leaf_node])
    error = ValueError("returned completion")

    completed = concurrent.futures.Future()
    completed.set_exception(error)
    pass_ = SimpleNamespace(
        final_errors={},
        futures={leaf_node: object()},
        completion_for=lambda node: completed if node is leaf_node else None,
    )
    assert Finalize.returned_dependency_error(holder, pass_) is error

    cancelled = concurrent.futures.Future()
    assert cancelled.cancel()
    pass_ = SimpleNamespace(
        final_errors={},
        futures={leaf_node: object()},
        completion_for=lambda node: cancelled if node is leaf_node else None,
    )
    assert Finalize.returned_dependency_error(holder, pass_) is None
