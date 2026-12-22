"""Hardening: serialization, retries, strict JSON, dropped handles, gather shapes."""

from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node
from sequence_extensions.flow._internal.recording.serialize import jsonable
from sequence_extensions.futures import RecursiveFuture


def _run(flow_node, *args, log=None, **flow_kwargs):
    with FlowExecutor(log=log, **flow_kwargs) as flow:
        return flow.run(construct_node(flow, flow_node, *args))


def test_cyclic_and_deep_results_are_marked(tmp_path):
    @node
    def cyclic():
        value = {}
        value["self"] = value
        return value

    run = _run(cyclic, log=tmp_path)
    record = next(r for r in RunLog.records(run.log) if r["record"] == "node")
    assert record["result"]["self"] == {"type": "dict", "cycle": True}

    @node
    def deep():
        value = []
        for _ in range(1200):
            value = [value]
        return value

    run = _run(deep, log=tmp_path / "deep")
    assert "depth_exceeded" in Path(run.log).read_text()


def test_surrogate_and_broken_str_results_are_logged(tmp_path):
    @node
    def surrogate():
        return "bad \ud800 text"

    run = _run(surrogate, log=tmp_path)
    assert all(json.loads(line) for line in Path(run.log).read_text().splitlines())

    class Bad:
        def __str__(self):
            raise RuntimeError("broken __str__")

    @node
    def bad():
        return Bad()

    run = _run(bad, log=tmp_path / "bad")
    record = next(r for r in RunLog.records(run.log) if r["record"] == "node")
    assert record["result"] == "<unprintable Bad>"


def test_many_zero_delay_retries_are_iterative():
    calls = {"n": 0}

    @node(retries=2000)
    def always_fails():
        calls["n"] += 1
        raise RuntimeError("boom")

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, always_fails)
        calls["n"] = 0
        with pytest.raises(RuntimeError, match="boom"):
            flow.run(graph)
    assert calls["n"] == 2001

    calls = {"n": 0}

    @node(retries=2000)
    def flaky():
        calls["n"] += 1
        if calls["n"] < 2001:
            raise RuntimeError("not yet")
        return calls["n"]

    assert _run(flaky, log=None).result == 2001


def test_non_finite_floats_are_strict_json(tmp_path):
    @node
    def weird():
        return {"nan": float("nan"), "inf": float("inf"), "ninf": float("-inf")}

    run = _run(weird, log=tmp_path)
    raw = Path(run.log).read_text()
    assert "NaN" not in raw and "Infinity" not in raw

    def reject(token):
        raise ValueError(token)

    for line in raw.splitlines():
        json.loads(line, parse_constant=reject)
    record = next(r for r in RunLog.records(run.log) if r["record"] == "node")
    assert record["result"] == {
        "nan": {"float": "nan"},
        "inf": {"float": "inf"},
        "ninf": {"float": "-inf"},
    }


def test_returned_failure_is_listed_in_failed_nodes(tmp_path):
    @node
    def bad():
        raise ValueError("returned")

    @node
    def root():
        return bad()

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(ValueError, match="returned") as excinfo:
            flow.run(construct_node(flow, root))
    run = excinfo.value.run
    assert run.status == "error"
    assert run.failed_nodes == (("root", "bad"),)
    end = next(r for r in RunLog.records(run.log) if r["record"] == "run_end")
    assert end["failed_nodes"] == [["root", "bad"]]


def test_retried_then_successful_node_is_not_a_failure(tmp_path):
    calls = {"n": 0}

    @node(retries=1)
    def flaky():
        calls["n"] += 1
        if calls["n"] == 1:
            raise ValueError("once")
        return 1

    run = _run(flaky, log=tmp_path)
    assert run.status == "ok" and run.failed_nodes == ()


def test_jsonable_disambiguates_dict_key_collisions():
    assert jsonable({1: "int", "1": "str"}) == {"1": "int", "1#str": "str"}
    assert jsonable({1: "a"}) == {"1": "a"}


def test_gather_mappings_proxy_userdict_and_tuple_subclass(tmp_path):
    @node
    def one(x):
        return x

    @node
    def proxy():
        return gather(MappingProxyType({"a": one(1)}))

    from collections import UserDict

    @node
    def userdict():
        return gather(UserDict({"a": one(1)}))

    class Pair(tuple):
        pass

    @node
    def pair():
        return gather(Pair((one(1), one(2))))

    with FlowExecutor(log=None) as flow:
        assert flow.run(construct_node(flow, proxy)).result == {"a": 1}
        assert flow.run(construct_node(flow, userdict)).result == {"a": 1}
        result = flow.run(construct_node(flow, pair)).result
    assert type(result) is Pair and result == (1, 2)


def test_unbound_graph_future_result_raises():
    gf = RecursiveFuture(lambda: 1)
    with pytest.raises(RuntimeError, match="no current outcome"):
        gf.result()


def test_guard_hook_is_generic_and_called_before_blocking():
    called = []

    def guard(future):
        called.append(future.name)
        raise RuntimeError("guard stop")

    gf = RecursiveFuture(lambda: 1, guard=guard)
    gf.name = "n"
    with pytest.raises(RuntimeError, match="guard stop"):
        gf.result()
    assert called == ["n"]
