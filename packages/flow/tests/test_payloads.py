"""Per-node ``save_payloads`` policy and run-log payload sidecars."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


def _node_records(path):
    return [record for record in RunLog.records(path) if record["record"] == "node"]


def _sidecar(log_path, record):
    return Path(log_path).parent / record["payload"]["path"]


@node(save_payloads=True)
def _process_payload(x):
    return {"value": x * 2}


@node
def _process_root():
    return _process_payload(21)


def test_node_save_payloads_defaults_sources_and_validation(tmp_path):
    with pytest.raises(ValueError, match="save_payloads"):
        node(lambda: 1, save_payloads="yes")

    @node
    def plain():
        return 1

    @node(save_payloads=True)
    def saving():
        return 2

    @node
    def root():
        return gather([plain(), saving()])

    with FlowExecutor(log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    records = {record["node"]: record for record in _node_records(run.log)}
    assert records["plain"]["policy"]["save_payloads"] is False
    assert records["plain"]["policy"]["source"]["save_payloads"] == "builtin"
    assert "payload" not in records["plain"]
    assert records["saving"]["policy"]["save_payloads"] is True
    assert records["saving"]["policy"]["source"]["save_payloads"] == "node"
    assert "payload" in records["saving"]


def test_override_and_plan_export_include_save_payloads(tmp_path):
    @node
    def leaf(x):
        return x * 2

    @node
    def root():
        return leaf(3)

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, root)
        assert graph.find("leaf").policy["save_payloads"] is False
        with pytest.raises(ValueError, match="save_payloads"):
            flow.override(graph, graph.find("leaf"), policy={"save_payloads": "yes"})
        flow.override(graph, graph.find("leaf"), policy={"save_payloads": True})
        assert graph.find("leaf").policy["save_payloads"] is True
        plan = flow.export_plan(graph)
        leaf_entry = next(entry for entry in plan["nodes"] if entry["name"] == "leaf")
        assert leaf_entry["policy"]["save_payloads"] is True
        run = flow.run(graph)
    record = next(record for record in _node_records(run.log) if record["node"] == "leaf")
    assert record["policy"]["save_payloads"] is True
    assert record["policy"]["source"]["save_payloads"] == "code"
    assert "payload" in record


def test_partial_policy_override_allows_builtin_fallback(tmp_path):
    @node(save_payloads=True)
    def declared():
        return "d"

    @node
    def defaulted():
        return "x"

    @node
    def root():
        return gather([declared(), defaulted()])

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, root)
        plan = flow.export_plan(graph)
        for name in ("declared", "defaulted"):
            plan["overrides"].append(
                {
                    "name": name,
                    "path": ["root", name],
                    "instance": 1,
                    "policy": {"retries": 0},
                }
            )
        loaded = construct_node(flow, root, plan=plan)
        assert loaded.find("declared").policy["save_payloads"] is True
        assert loaded.find("defaulted").policy["save_payloads"] is False
        run = flow.run(loaded)
    records = {record["node"]: record for record in _node_records(run.log)}
    assert records["declared"]["policy"]["save_payloads"] is True
    assert records["declared"]["policy"]["source"]["save_payloads"] == "node"
    assert "payload" in records["declared"]
    assert records["defaulted"]["policy"]["save_payloads"] is False
    assert records["defaulted"]["policy"]["source"]["save_payloads"] == "builtin"
    assert "payload" not in records["defaulted"]


def test_plan_save_payloads_resolves_with_plan_source(tmp_path):
    @node
    def leaf():
        return 1

    @node
    def root():
        return leaf()

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, root)
        plan = flow.export_plan(graph)
        plan["overrides"].append(
            {
                "name": "leaf",
                "path": ["root", "leaf"],
                "instance": 1,
                "policy": {"save_payloads": True},
            }
        )
        loaded = construct_node(flow, root, plan=plan)
        run = flow.run(loaded)
    record = next(record for record in _node_records(run.log) if record["node"] == "leaf")
    assert record["policy"]["save_payloads"] is True
    assert record["policy"]["source"]["save_payloads"] == "plan"
    assert "payload" in record


def test_sidecar_content_ref_hash_naming_and_graph_record(tmp_path):
    @node(save_payloads=True)
    def compute(x, scale=2):
        return {"product": x * scale}

    @node
    def root():
        return compute(5, scale=3)

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, root)
        run = flow.run(graph)
    log_path = Path(run.log)
    record = next(record for record in _node_records(log_path) if record["node"] == "compute")
    sidecar = _sidecar(log_path, record)
    assert sidecar.exists()
    assert sidecar.parent == log_path.parent / f"{log_path.stem}.payloads"
    assert sidecar.parent.parent == log_path.parent
    assert record["payload"]["path"].startswith(f"{log_path.stem}.payloads/")
    assert sidecar.name.startswith("root-compute-i1-a1-p1-")
    assert sidecar.suffix == ".json"
    data = sidecar.read_bytes()
    assert record["payload"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert json.loads(data) == {
        "args": [5],
        "kwargs": {"scale": 3},
        "result": {"product": 15},
    }
    memories = [
        item
        for item in graph.records
        if item.get("record") == "node" and item.get("node") == "compute"
    ]
    assert memories[0]["payload"] == record["payload"]


def test_non_save_node_has_no_payload_or_sidecar(tmp_path):
    @node
    def plain():
        return 1

    @node
    def root():
        return plain()

    with FlowExecutor(log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    assert all("payload" not in record for record in _node_records(run.log))
    assert not (tmp_path / f"{run.run_id}.payloads").exists()


def test_retries_get_distinct_sidecars(tmp_path):
    counter = tmp_path / "counter"
    counter.write_text("0", encoding="utf-8")

    @node(retries=2, retry_delay_seconds=0.0, save_payloads=True)
    def flaky(path):
        attempt = int(Path(path).read_text(encoding="utf-8")) + 1
        Path(path).write_text(str(attempt), encoding="utf-8")
        if attempt < 3:
            raise RuntimeError(f"transient {attempt}")
        return "ok"

    @node
    def root():
        return flaky(counter)

    with FlowExecutor(log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    records = [record for record in _node_records(run.log) if record["node"] == "flaky"]
    assert [record["attempt"] for record in records] == [1, 2, 3]
    paths = [record["payload"]["path"] for record in records]
    assert len(set(paths)) == 3
    for record in records:
        sidecar = _sidecar(run.log, record)
        assert sidecar.exists()
        assert record["payload"]["sha256"] == hashlib.sha256(sidecar.read_bytes()).hexdigest()
    first = json.loads(_sidecar(run.log, records[0]).read_text(encoding="utf-8"))
    last = json.loads(_sidecar(run.log, records[2]).read_text(encoding="utf-8"))
    assert "result" not in first
    assert first["error"]["type"] == "RuntimeError"
    assert last["result"] == "ok"


def test_skipped_node_has_no_policy_or_payload(tmp_path):
    @node(save_payloads=True)
    def boom():
        raise ValueError("upstream failed")

    @node(save_payloads=True)
    def downstream(x):
        return x

    @node
    def root():
        return downstream(boom())

    with FlowExecutor(log=tmp_path) as flow:
        with pytest.raises(ValueError, match="upstream failed"):
            flow.run(construct_node(flow, root))
    log_path = next(tmp_path.glob("*.jsonl"))
    skipped = next(record for record in _node_records(log_path) if record["node"] == "downstream")
    assert skipped["status"] == "skipped"
    assert "policy" not in skipped and "payload" not in skipped
    sidecars = list((tmp_path / f"{log_path.stem}.payloads").glob("*.json"))
    assert not any("downstream" in sidecar.name for sidecar in sidecars)


def test_sidecar_uses_complete_log_values(tmp_path):
    @node(save_payloads=True)
    def bulky(items):
        return list(range(20))

    @node
    def root():
        return bulky(list(range(20)))

    with FlowExecutor(log=tmp_path) as flow:
        run = flow.run(construct_node(flow, root))
    record = next(record for record in _node_records(run.log) if record["node"] == "bulky")
    assert record["args"] == [list(range(20))]
    assert record["result"] == list(range(20))
    payload = json.loads(_sidecar(run.log, record).read_text(encoding="utf-8"))
    assert payload == {
        "args": [list(range(20))],
        "kwargs": {},
        "result": list(range(20)),
    }


def test_process_mode_capture(tmp_path):
    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        graph = construct_node(flow, _process_root)
        run = flow.run(graph)
    record = next(
        record for record in _node_records(run.log) if record["node"] == "_process_payload"
    )
    assert record["policy"]["save_payloads"] is True
    assert (
        record["payload"]["sha256"]
        == hashlib.sha256(_sidecar(run.log, record).read_bytes()).hexdigest()
    )
    assert json.loads(_sidecar(run.log, record).read_text(encoding="utf-8")) == {
        "args": [21],
        "kwargs": {},
        "result": {"value": 42},
    }
    in_memory = next(
        item
        for item in graph.records
        if item.get("record") == "node" and item.get("node") == "_process_payload"
    )
    assert in_memory["payload"] == record["payload"]


def test_fixed_clock_sidecars_deterministic_and_stale_cleared(tmp_path):
    @node(save_payloads=True)
    def leaf(x):
        return {"b": x, "a": [x]}

    @node
    def root():
        return gather([leaf(1), leaf(2)])

    log_dir = tmp_path / "logs"
    sidecar_dir = log_dir / "root-fixed.payloads"
    sidecar_dir.mkdir(parents=True)
    stale = sidecar_dir / "stale.json"
    stale.write_text('{"stale": true}\n', encoding="utf-8")

    def run_once():
        with FlowExecutor(log=log_dir, fixed_clock=True) as flow:
            flow.run(construct_node(flow, root))
        log_path = log_dir / "root-fixed.jsonl"
        records = [record for record in _node_records(log_path) if record["node"] == "leaf"]
        return {
            record["payload"]["path"]: _sidecar(log_path, record).read_bytes() for record in records
        }

    first = run_once()
    assert not stale.exists()
    assert len(first) == 2
    for data in first.values():
        document = json.loads(data)
        assert set(document) == {"args", "kwargs", "result"}
        assert list(document["result"]) == ["a", "b"]
    second = run_once()
    assert second == first
    assert not stale.exists()


@pytest.mark.parametrize("log", [None, ""], ids=["none", "empty"])
def test_save_payloads_with_disabled_log_fails_loudly(log):
    @node(save_payloads=True)
    def leaf():
        return 1

    @node
    def root():
        return leaf()

    with FlowExecutor(log=log) as flow:
        with pytest.raises(RuntimeError, match="save_payloads"):
            flow.run(construct_node(flow, root))


def test_direct_call_save_payloads_with_disabled_log_fails():
    @node(save_payloads=True)
    def leaf():
        return 1

    @node
    def root():
        return leaf()

    with FlowExecutor(log=None) as flow:
        with pytest.raises(RuntimeError, match="save_payloads"):
            flow.run(construct_node(flow, root))


def test_process_mode_disabled_log_fails_in_parent():
    with FlowExecutor(process_workers=1, log=None) as flow:
        with pytest.raises(RuntimeError, match="save_payloads"):
            flow.run(construct_node(flow, _process_root))
