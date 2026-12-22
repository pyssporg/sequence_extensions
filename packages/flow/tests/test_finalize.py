"""Finalize cause resolution: gather dependencies, futures, and process children."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.flow._internal.execution.finalize import Finalize
from sequence_extensions.flow._internal.execution.outcome import ResolvedOutcome
from sequence_extensions.flow._internal.execution.pass_engine import Pass
from sequence_extensions.flow._internal.execution.process import ChildResult


def test_audit_outcome_has_no_unused_result_method():
    outcome = ResolvedOutcome("ok", 1)
    assert outcome.value == 1
    assert not hasattr(outcome, "result")


def test_pass_has_no_duplicate_final_error_cache():
    ctx = SimpleNamespace()
    pass_ = Pass(ctx, None, mode="run")
    assert ctx.pass_obj is pass_
    assert not hasattr(pass_, "final_errors")


def test_failed_gather_dependency_cause_reaches_dependent_skip(tmp_path):
    @node
    def boom():
        raise ValueError("upstream failed")

    @node
    def leaf(x):
        return x

    @node
    def root():
        return leaf(gather([boom()]))

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(ValueError, match="upstream failed"):
            flow.run(construct_node(flow, root))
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
        first = boom()
        return join(gather([first]), gather([first]))

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        join_node = graph.find("join")
        boom_node = graph.find("boom")
        pass_ = SimpleNamespace(futures={})
        assert Finalize.dependency_error_for_node(join_node, pass_) is None

        with pytest.raises(ValueError, match="upstream"):
            flow.run(graph)
        error = Finalize.dependency_error_for_node(join_node, pass_)
        assert isinstance(error, ValueError)
        assert str(error) == "upstream"
        assert join_node._future.failure_origin.step is boom_node._future


def test_dependency_error_for_node_reads_future_outcomes():
    @node
    def boom():
        raise ValueError("upstream")

    @node
    def leaf(x):
        return x

    @node
    def root():
        return leaf(boom())

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        leaf_node = graph.find("leaf")
        pass_ = SimpleNamespace()
        assert Finalize.dependency_error_for_node(leaf_node, pass_) is None
        with pytest.raises(ValueError, match="upstream"):
            flow.run(graph)
        error = Finalize.dependency_error_for_node(leaf_node, pass_)
        assert isinstance(error, ValueError)


def test_finalize_pending_without_state_accepts_only_child_results():
    @node
    def leaf():
        return 1

    @node
    def root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        node_leaf = construct_node(flow, root).find("leaf")

    group1 = SimpleNamespace(
        pending=SimpleNamespace(state=None, attempt=1),
        entries=[],
    )
    inner_pending = None
    Finalize.finalize_pending(None, None, inner_pending, group1)
    assert group1.entries == []

    group2 = SimpleNamespace(
        pending=SimpleNamespace(state=None, attempt=1),
        entries=[],
    )
    inner_plain = ResolvedOutcome("ok", 5, None, None)
    Finalize.finalize_pending(None, None, inner_plain, group2)
    assert group2.entries == []

    group3 = SimpleNamespace(
        pending=SimpleNamespace(state=None, attempt=2),
        entries=[],
    )
    inner_child = ResolvedOutcome(
        "ok",
        ChildResult(
            value=7,
            records=[{"record": "node", "node": "leaf", "attempt": 1, "status": "ok"}],
            draft={"record": "node", "node": "leaf", "attempt": 0, "status": "ok"},
        ),
        None,
        None,
    )
    Finalize.finalize_pending(node_leaf, None, inner_child, group3)
    assert [entry["attempt"] for entry in group3.entries] == [1, 2]


def test_returned_node_failure_cause_reaches_parent_record(tmp_path):
    @node
    def boom():
        raise ValueError("returned failed")

    @node
    def composite():
        return boom()

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(ValueError, match="returned failed"):
            flow.run(construct_node(flow, composite))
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


def test_returned_failure_uses_public_returned_dependency_and_origin():
    @node
    def boom():
        raise ValueError("returned outcome")

    @node
    def failing_root():
        return boom()

    @node
    def leaf():
        return 1

    @node
    def ok_root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, failing_root)
        with pytest.raises(ValueError, match="returned outcome"):
            flow.run(graph)
        returned = graph._root._future.returned_dependency
        assert returned is graph.find("boom")._future
        assert returned.failure_origin.step is returned
        assert isinstance(
            Finalize.dependency_error_for_node(graph._root, SimpleNamespace()),
            ValueError,
        )

        ok_graph = construct_node(flow, ok_root)
        flow.run(ok_graph)
        returned_ok = ok_graph._root._future.returned_dependency
        assert returned_ok is ok_graph.find("leaf")._future
        assert (
            Finalize.dependency_error_for_node(ok_graph._root, SimpleNamespace())
            is None
        )


def test_returned_work_resolved_value_is_logged_without_handle(tmp_path):
    @node
    def leaf():
        return 41

    @node
    def composite():
        return leaf()

    with FlowExecutor(log=tmp_path) as flow:
        run = flow.run(construct_node(flow, composite))
    assert run.result == 41
    records = RunLog.records(run.log)
    by_name = {r["node"]: r for r in records if r.get("record") == "node"}
    assert by_name["leaf"]["result"] == 41
    assert by_name["composite"]["result"] == 41
    assert records[-1]["result"] == 41
