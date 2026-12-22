"""Attempt-record ordinals and parent/child identity across retries."""

from __future__ import annotations

from types import SimpleNamespace

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, node
from sequence_extensions.flow._internal.execution.attempt import AttemptState
from sequence_extensions.flow._internal.execution.finalize import Finalize
from sequence_extensions.flow._internal.execution.outcome import ResolvedOutcome
from sequence_extensions.flow._internal.execution.pass_engine import Pending


def test_pending_record_uses_callback_ordinal_over_state_ordinal():
    @node
    def leaf():
        return 1

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, leaf)
    state = AttemptState(1, (), {})
    group = SimpleNamespace(pending=Pending(2, state), entries=[])
    pass_ = SimpleNamespace(ctx=SimpleNamespace(run_id="callback-ordinal", runlog=None))

    Finalize.finalize_pending(
        graph.find("leaf"),
        pass_,
        ResolvedOutcome("ok", 7, None, None),
        group,
    )

    assert len(group.entries) == 1
    record = group.entries[0]
    assert record["attempt"] == 2
    assert record["status"] == "ok"
    assert record["result"] == 7
    assert record["worker"] == state.worker


def test_returned_child_keeps_identity_on_parent_attempt_two(tmp_path):
    parent_calls = []

    @node
    def child(value):
        return value

    @node(retries=1, retry_delay_seconds=0.0)
    def parent():
        parent_calls.append(len(parent_calls) + 1)
        if len(parent_calls) == 1:
            raise RuntimeError("retry once")
        return child("second attempt")

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(flow.construct(parent()))

    assert run.result == "second attempt"
    assert parent_calls == [1, 2]
    records = [r for r in RunLog.records(run.log) if r["record"] == "node"]
    parents = [r for r in records if r["node"] == "parent"]
    children = [r for r in records if r["node"] == "child"]
    assert [(r["attempt"], r["status"]) for r in parents] == [(1, "error"), (2, "ok")]
    assert len(children) == 1
    child_record = children[0]
    assert child_record["attempt"] == 1
    assert child_record["parent_attempt"] == 2
    assert child_record["path"] == ["parent", "child"]
    assert child_record["instance"] == 1
    assert child_record["result"] == "second attempt"
    assert parents[1]["duration_ms"] >= child_record["duration_ms"]
