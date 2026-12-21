"""Nesting, gather shapes, returned futures, composite policy."""

from __future__ import annotations

import time
from collections import namedtuple

import pytest

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.futures import unpack


def _node_records(log_path):
    return [r for r in RunLog.records(log_path) if r["record"] == "node"]


def test_nesting_and_composite_fanout_on_one_worker(tmp_path):
    @node
    def leaf(x):
        time.sleep(0.005)
        return x * 2

    @node
    def middle():
        return gather([leaf.submit(i) for i in range(4)])

    @node
    def outer():
        return middle.submit()

    @node
    def pipeline():
        return outer.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(flow.construct(pipeline))
    assert run.result == [0, 2, 4, 6]
    records = _node_records(run.log)
    middle_rec = next(r for r in records if r["node"] == "middle")
    assert middle_rec["path"] == ["pipeline", "outer", "middle"]
    assert middle_rec["result"] == [0, 2, 4, 6]
    leaf_records = [r for r in records if r["node"] == "leaf"]
    assert len(leaf_records) == 4
    assert {tuple(r["path"]) for r in leaf_records} == {("pipeline", "outer", "middle", "leaf")}
    assert records.index(middle_rec) > max(records.index(r) for r in leaf_records)


def test_gather_accepts_single_future_empty_and_generator(tmp_path):
    @node
    def leaf(x):
        return x

    @node
    def single():
        return gather(leaf.submit(7))

    @node
    def empty():
        return gather([])

    @node
    def generated():
        return gather(leaf.submit(i) for i in range(3))

    with FlowExecutor(log=None) as flow:
        assert flow.run(flow.construct(single)).result == [7]
        assert flow.run(flow.construct(empty)).result == []
        assert flow.run(flow.construct(generated)).result == [0, 1, 2]


def test_gather_preserves_container_shape(tmp_path):
    pair = namedtuple("pair", "left right")

    @node
    def leaf(x):
        return x * 2

    @node
    def shaped():
        one = leaf.submit(1)
        return gather(
            {
                "list": [one, leaf.submit(2)],
                "nested": {"dict": {"leaf": leaf.submit(3)}},
                "tuple": (leaf.submit(4),),
                "set": {leaf.submit(5)},
                "frozenset": frozenset({leaf.submit(6)}),
                "pair": pair(one, leaf.submit(7)),
                "mixed": {"kept": "text", "leaf": leaf.submit(8)},
            }
        )

    with FlowExecutor(log=tmp_path) as flow:
        result = flow.run(flow.construct(shaped)).result
    assert result == {
        "list": [2, 4],
        "nested": {"dict": {"leaf": 6}},
        "tuple": (8,),
        "set": {10},
        "frozenset": frozenset({12}),
        "pair": pair(2, 14),
        "mixed": {"kept": "text", "leaf": 16},
    }
    assert type(result["pair"]) is pair


def test_gather_outside_graph_raises(tmp_path):
    @node
    def leaf(x):
        return x

    with pytest.raises(RuntimeError, match="active flow graph"):
        gather(leaf.submit(1) if False else [])


def test_returned_container_of_nodes_is_awaited(tmp_path):
    @node
    def leaf(x):
        return x * 2

    @node
    def composite():
        return unpack([leaf.submit(1), leaf.submit(2)])

    with FlowExecutor(log=None) as flow:
        run = flow.run(flow.construct(composite))
    assert run.result == [2, 4]


def test_composite_failure_is_recorded_and_propagates(tmp_path):
    @node
    def boom(x):
        raise ValueError("boom")

    @node
    def composite():
        return gather([boom.submit(1), boom.submit(2)])

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        with pytest.raises(ValueError, match="boom"):
            flow.run(flow.construct(composite))
    records = _node_records(next(tmp_path.glob("*.jsonl")))
    assert any(r["node"] == "boom" and r["status"] == "error" for r in records)
    composite_rec = next(r for r in records if r["node"] == "composite")
    assert composite_rec["status"] == "error"
    assert RunLog.records(next(tmp_path.glob("*.jsonl")))[-1]["status"] == "error"


def test_composite_timeout_bounds_only_its_own_body(tmp_path):
    @node
    def slow():
        time.sleep(0.1)
        return 1

    @node(timeout=0.05)
    def composite():
        return slow.submit()

    with FlowExecutor(max_workers=1, log=tmp_path) as flow:
        run = flow.run(flow.construct(composite))
    assert run.status == "ok" and run.result == 1
    records = _node_records(run.log)
    composite_rec = next(r for r in records if r["node"] == "composite")
    slow_rec = next(r for r in records if r["node"] == "slow")
    assert composite_rec["status"] == "ok"
    assert slow_rec["status"] == "ok"


def test_failure_logs_reachable_future_subtree(tmp_path):
    @node
    def slow():
        raise ValueError("root failed")

    @node
    def composite():
        return slow.submit()

    @node
    def root():
        return composite.submit()

    with FlowExecutor(max_workers=2, log=tmp_path) as flow:
        with pytest.raises(ValueError, match="root failed"):
            flow.run(flow.construct(root))
    records = RunLog.records(next(tmp_path.glob("*.jsonl")))
    assert records[-1]["record"] == "run_end"
    nodes = {r.get("node"): r.get("status") for r in records if r["record"] == "node"}
    assert nodes == {"root": "error", "composite": "error", "slow": "error"}


def test_fixed_clock_concurrent_fanout_is_byte_stable(tmp_path):
    @node
    def leaf(x):
        return x * 2

    @node
    def campaign():
        return gather([leaf.submit(i) for i in range(4)])

    def run_once():
        with FlowExecutor(log=tmp_path, max_workers=4, fixed_clock=True) as flow:
            flow.run(flow.construct(campaign))
        return (tmp_path / "campaign-fixed.jsonl").read_bytes()

    first = run_once()
    assert run_once() == first
