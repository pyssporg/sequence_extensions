"""flow-plan/3 graph documents: export_plan, override, reset_overrides, load, validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, gather, node


def _campaign():
    ran = {"simulate": 0, "evaluate": 0, "verdict": 0}

    @node
    def simulate(case: Path, out_dir: Path) -> Path:
        ran["simulate"] += 1
        return out_dir / (case.stem + ".sim")

    @node
    def evaluate(sim: Path, tolerance: float, out_dir: Path) -> Path:
        ran["evaluate"] += 1
        return out_dir / (sim.stem + ".eval")

    @node
    def verdict(evals: list[Path], out_dir: Path) -> Path:
        ran["verdict"] += 1
        return out_dir / "verdict.txt"

    @node
    def campaign(cases_dir: Path, tolerance: float, out_dir: Path) -> Path:
        cases = sorted(cases_dir.glob("*.csv"))
        sims = [simulate(c, out_dir) for c in cases]
        evals = [evaluate(s, tolerance, out_dir) for s in sims]
        return verdict(gather(evals), out_dir)

    return campaign, ran


def _write_cases(tmp_path, *names):
    for name in names:
        (tmp_path / name).write_text("x")


def test_export_plan_is_flow_plan_3_without_executor_settings(tmp_path):
    _write_cases(tmp_path, "a.csv", "b.csv")
    campaign, ran = _campaign()
    out_dir = tmp_path / "out"
    with FlowExecutor(log=tmp_path / "logs") as flow:
        graph = construct_node(flow, campaign, tmp_path, 0.5, out_dir)
        doc = flow.export_plan(graph)

    assert doc["schema"] == "flow-plan/3"
    assert "options" not in doc
    assert ran == {"simulate": 0, "evaluate": 0, "verdict": 0}
    assert not (tmp_path / "logs").exists()
    # Root inputs always carry their values (needed to load an inspection plan).
    assert [p["name"] for p in doc["parameters"]] == ["cases_dir", "tolerance", "out_dir"]
    assert all("value" in p for p in doc["parameters"])
    assert [n["name"] for n in doc["nodes"]] == [
        "simulate",
        "simulate",
        "evaluate",
        "evaluate",
        "gather",
        "verdict",
    ]
    assert [n["instance"] for n in doc["nodes"]] == [1, 2, 1, 2, 1, 1]
    assert all("value" not in p for n in doc["nodes"] for p in n["params"])
    assert all("auto_resolve" in n for n in doc["nodes"])
    assert all(
        n["policy"]
        == {
            "retries": 0,
            "retry_delay_seconds": 0.0,
            "timeout": None,
            "save_payloads": False,
        }
        for n in doc["nodes"]
    )


def test_export_plan_values_true_keeps_node_values_and_read_only_reasons(tmp_path):
    _write_cases(tmp_path, "a.csv")
    campaign, _ = _campaign()
    out_dir = tmp_path / "out"
    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign, tmp_path, 0.5, out_dir)
        doc = flow.export_plan(graph, values=True)
    evaluate = next(n for n in doc["nodes"] if n["name"] == "evaluate")
    eparams = {p["name"]: p for p in evaluate["params"]}
    assert eparams["sim"]["read_only"] is True
    assert "supplied by another step" in eparams["sim"]["reason"]
    assert "value" not in eparams["sim"]
    assert eparams["tolerance"]["value"] == 0.5
    assert eparams["tolerance"].get("read_only") is not True
    simulate = next(n for n in doc["nodes"] if n["name"] == "simulate")
    params = {p["name"]: p for p in simulate["params"]}
    assert params["case"]["read_only"] is True
    assert "explicitly" in params["case"]["reason"]
    assert "value" in params["case"]


def test_export_plan_deterministic_and_writes_plain_json(tmp_path):
    _write_cases(tmp_path, "a.csv", "b.csv")
    campaign, _ = _campaign()
    with FlowExecutor(log=None) as flow:
        g1 = construct_node(flow, campaign, tmp_path, 0.5, tmp_path / "out")
        g2 = construct_node(flow, campaign, tmp_path, 0.5, tmp_path / "out")
        first = flow.export_plan(g1)
        second = flow.export_plan(g2)
        path = tmp_path / "plan.json"
        flow.export_plan(g1, path)
    assert first == second
    assert json.loads(path.read_text(encoding="utf-8")) == first


def test_construct_from_plan_round_trips_and_decodes_paths(tmp_path):
    _write_cases(tmp_path, "a.csv", "b.csv")
    campaign, ran = _campaign()
    out_dir = tmp_path / "out"
    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign, tmp_path, 0.5, out_dir)
        plan = flow.export_plan(graph)
        loaded = construct_node(flow, campaign, plan=json.loads(json.dumps(plan)))
        run = flow.run(loaded)
    assert run.result == out_dir / "verdict.txt"
    assert ran == {"simulate": 2, "evaluate": 2, "verdict": 1}


def test_construct_from_plan_path_and_root_input_named_plan(tmp_path):
    @node
    def flow_root(plan: int):
        return plan * 2

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, flow_root, 21)
        plan_path = tmp_path / "plan.json"
        flow.export_plan(graph, plan_path)
        loaded = construct_node(flow, flow_root, plan=plan_path)
        assert flow.run(loaded).result == 42


def test_construct_plan_rejects_unknown_input_node_setting_and_missing_required(tmp_path):
    _write_cases(tmp_path, "a.csv")
    campaign, _ = _campaign()
    out_dir = tmp_path / "out"
    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign, tmp_path, 0.5, out_dir)
        base = flow.export_plan(graph)
        with pytest.raises(ValueError, match="schema"):
            construct_node(flow, campaign, plan={**base, "schema": "flow-plan/2"})
        with pytest.raises(ValueError, match="unknown setting"):
            construct_node(flow, campaign, plan={**base, "options": {}})
        bad_input = json.loads(json.dumps(base))
        bad_input["parameters"].append(
            {"name": "nope", "type": "", "required": False, "default": None, "value": 1}
        )
        with pytest.raises(ValueError, match="unknown root input"):
            construct_node(flow, campaign, plan=bad_input)
        bad_node = json.loads(json.dumps(base))
        bad_node["nodes"].append(
            {
                "id": 99,
                "name": "missing",
                "kind": "node",
                "path": ["campaign", "missing"],
                "instance": 1,
                "auto_resolve": False,
                "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": None},
                "params": [],
            }
        )
        with pytest.raises(ValueError, match="unknown node"):
            construct_node(flow, campaign, plan=bad_node)
        missing = json.loads(json.dumps(base))
        missing["parameters"][0]["required"] = True
        missing["parameters"][0].pop("value", None)
        with pytest.raises(ValueError, match="missing required root parameter"):
            construct_node(flow, campaign, plan=missing)


def test_override_targets_identity_and_rejects_bare_name(tmp_path):
    @node
    def compute(x: int, scale: int = 1) -> int:
        return x * scale

    @node
    def flow_root():
        return gather([compute(1), compute(2)])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, flow_root)
        with pytest.raises(ValueError, match="bare name is not a target"):
            flow.override(graph, "compute", params={"scale": 3})
        second = graph.find("compute", instance=2)
        flow.override(graph, second, params={"scale": 10})
        assert flow.run(graph).result == [1, 20]
        flow.reset_overrides(graph, second)
        assert flow.run(graph).result == [1, 2]


def test_override_names_parameter_read_only_refused(tmp_path):
    @node
    def leaf(x, y=2):
        return x * y

    @node
    def root():
        return leaf(3)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        leaf_node = graph.find("leaf")
        with pytest.raises(ValueError, match="read-only"):
            flow.override(graph, leaf_node, params={"x": 5})
        flow.override(graph, leaf_node, params={"y": 5})
        assert flow.run(graph).result == 15


def test_override_propagated_parameter_and_reset_overrides(tmp_path):
    @node(auto_resolve=True)
    def prepare(case):
        return {"case": case}

    @node
    def expand(limit):
        return gather([prepare(f"c{i}") for i in range(limit)])

    @node(auto_resolve=True)
    def campaign_auto(limit):
        return expand(limit)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign_auto, 2)
        graph.find("expand").auto_resolve = True
        flow.resolve(graph)
        assert len([n for n in graph.nodes if n.name == "prepare"]) == 2
        flow.override(graph, graph.find("expand"), params={"limit": 3})
        flow.resolve(graph, graph.find("expand"))
        flow.resolve(graph)
        assert len([n for n in graph.nodes if n.name == "prepare"]) == 3
        flow.reset_overrides(graph, graph.find("expand"))
        flow.resolve(graph, graph.find("expand"))
        flow.resolve(graph)
        assert len([n for n in graph.nodes if n.name == "prepare"]) == 2


def test_override_root_params_and_unknown_keys(tmp_path):
    @node
    def compute(x, scale=1):
        return x * scale

    @node
    def flow_root(x, scale=1):
        return compute(x, scale)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, flow_root, 2)
        with pytest.raises(ValueError, match="unknown parameter"):
            flow.override(graph, graph.find("compute"), params={"nope": 1})
        with pytest.raises(ValueError, match="unknown policy key"):
            flow.override(graph, graph.find("compute"), policy={"nope": 1})
        with pytest.raises(ValueError, match="retries"):
            flow.override(graph, graph.find("compute"), policy={"retries": -1})
        flow.override(graph, None, params={"scale": 5})
        assert flow.run(graph).result == 10
        flow.reset_overrides(graph, None)
        assert flow.run(graph).result == 2


def test_forwarded_parameter_identity_tracks_override_reset_and_invalidation():
    forwarded = object()
    other = object()
    replacement = object()
    use_forwarded = True

    @node
    def leaf(value):
        return value

    @node
    def root(value):
        return leaf(value if use_forwarded else forwarded)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root, forwarded)
        assert graph.find("leaf")._spec("value").settable is True

        use_forwarded = False
        flow.override(graph, None, params={"value": other})
        assert flow.run(graph).result is forwarded
        leaf_node = graph.find("leaf")
        assert leaf_node._spec("value").read_only is True
        with pytest.raises(ValueError, match="read-only"):
            flow.override(graph, leaf_node, params={"value": replacement})

        use_forwarded = True
        flow.reset_overrides(graph, None)
        assert flow.run(graph).result is forwarded
        leaf_node = graph.find("leaf")
        assert leaf_node._spec("value").settable is True
        flow.override(graph, leaf_node, params={"value": replacement})
        assert flow.run(graph).result is replacement
        flow.reset_overrides(graph, leaf_node)
        assert flow.run(graph).result is forwarded


def test_plan_loaded_policy_and_override_precedence(tmp_path):
    @node(retries=0)
    def flaky():
        flaky.n = getattr(flaky, "n", 0) + 1
        if flaky.n == 1:
            raise ValueError("first")
        return "ok"

    @node
    def flow_root():
        return flaky()

    with FlowExecutor(log=tmp_path) as flow:
        graph = construct_node(flow, flow_root)
        assert graph.find("flaky").policy["retries"] == 0
        flow.override(graph, graph.find("flaky"), policy={"retries": 1})
        plan = flow.export_plan(graph, values=True)
        assert plan["nodes"][0]["policy"]["retries"] == 1
        loaded = construct_node(flow, flow_root, plan=plan)
        assert loaded.find("flaky").policy["retries"] == 1
        flaky.n = 0
        run = flow.run(loaded)
        assert run.result == "ok"
        from sequence_extensions.flow import RunLog

        recs = [r for r in RunLog.records(run.log) if r.get("node") == "flaky"]
        assert recs[0]["policy"]["source"]["retries"] == "plan"


def test_auto_resolve_export_plan_and_load(tmp_path):
    @node(auto_resolve=True)
    def prepare(case):
        return {"case": case}

    @node
    def expand(limit):
        return gather([prepare(f"c{i}") for i in range(limit)])

    @node
    def campaign(limit):
        return expand(limit)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, campaign, 2)
        flow.enable_auto_resolve(graph, graph.find("expand"))
        flow.resolve(graph)
        plan = flow.export_plan(graph)
        assert any(n["auto_resolve"] for n in plan["nodes"])
        loaded = construct_node(flow, campaign, plan=plan)
        snapshot = flow.resolve(loaded)
        assert any(n.auto_resolve for n in loaded.nodes if n.name == "expand")
        assert snapshot[loaded.find("prepare", instance=1)] == {"case": "c0"}


def test_override_sets_auto_resolve_and_rejects_non_bool(tmp_path):
    @node
    def leaf(x):
        return x

    @node
    def root():
        return gather([leaf(1), leaf(2)])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        leaf1 = graph.find("leaf", instance=1)
        assert leaf1.auto_resolve is False
        with pytest.raises(ValueError, match="auto_resolve must be true or false"):
            flow.override(graph, leaf1, auto_resolve="yes")
        assert leaf1.auto_resolve is False
        flow.override(graph, leaf1, auto_resolve=True)
        assert leaf1.auto_resolve is True
        assert graph.find("leaf", instance=2).auto_resolve is False


def test_enable_auto_resolve_marks_only_one_node(tmp_path):
    @node
    def leaf(x):
        return x

    @node
    def root():
        return gather([leaf(1), leaf(2)])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        leaf1 = graph.find("leaf", instance=1)
        flow.enable_auto_resolve(graph, leaf1)
        assert leaf1.auto_resolve is True
        assert graph.find("leaf", instance=2).auto_resolve is False
        snapshot = flow.resolve(graph)
        assert snapshot[leaf1] == 1
        assert graph.find("leaf", instance=2) not in snapshot


def test_export_plan_values_and_plan_load_with_node_override(tmp_path):
    @node
    def compute(x, scale=1):
        return x * scale

    @node
    def flow_root():
        return gather([compute(2), compute(3)])

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, flow_root)
        node1 = graph.find("compute", instance=1)
        flow.override(graph, node1, params={"scale": 10})
        plan = flow.export_plan(graph, values=True)
        loaded = construct_node(flow, flow_root, plan=plan)
        assert flow.run(loaded).result == [20, 3]
