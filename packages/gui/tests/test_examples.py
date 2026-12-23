"""The runnable GUI sample is part of the test suite.

The ``imaginary_flow`` project is copied to a temp directory and exercised
through the GUI adapter and the runner CLI, so the sample cannot drift from
the code or the documented commands.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from seq_ext_gui.app import create_app
from seq_ext_gui.contracts import to_engine_plan
from sequence_extensions.flow import RunLog

REPO_ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = REPO_ROOT / "packages"
PACKAGE_SRC = [
    REPO_ROOT / "packages" / package / "src"
    for package in ("ext", "futures", "flow", "runner", "gui", "umbrella")
]
FLOW_RUNNER = Path(sys.executable).with_name("flow-runner")
SAMPLE = EXAMPLES / "gui" / "examples" / "imaginary_flow"


def _copy_sample(tmp_path):
    run_dir = tmp_path / "imaginary_flow"
    shutil.copytree(
        SAMPLE,
        run_dir,
        ignore=shutil.ignore_patterns("_out", "__pycache__", ".seq_ext_gui"),
    )
    return run_dir


def _flow_runner_command():
    """Prefer the installed console script; fall back to the module entry."""
    if FLOW_RUNNER.exists():
        return [str(FLOW_RUNNER)]
    return [sys.executable, "-m", "sequence_extensions.flow_runner"]


def _pipeline_plan(client, simulations=2):
    planned = client.post(
        "/api/evaluate",
        json={
            "flow_file": "flows.py",
            "flow_name": "pipeline",
            "root_inputs": {"simulations": simulations},
            "expand_auto": False,
        },
    )
    assert planned.status_code == 200
    body = planned.json()
    assert body["ok"] is True, body
    plan = to_engine_plan(body["plan"])
    assert plan["schema"] == "flow-plan/4"
    assert plan["nodes"] == []
    plan["overrides"] = [
        {
            "name": "pipeline",
            "path": ["pipeline"],
            "instance": 1,
            "auto_resolve": True,
        }
    ]
    composed = client.post(
        "/api/evaluate",
        json={"flow_file": "flows.py", "flow_name": "pipeline", "plan": plan},
    )
    assert composed.status_code == 200
    body = composed.json()
    assert body["ok"] is True, body
    return to_engine_plan(body["plan"])


def _execute_plan(client, plan):
    started = client.post(
        "/api/execute",
        json={"flow_file": "flows.py", "flow_name": "pipeline", "plan": plan},
    )
    assert started.status_code == 200, started.text
    job_id = started.json()["job_id"]
    deadline = time.monotonic() + 60.0
    while time.monotonic() < deadline:
        status = client.get(f"/api/jobs/{job_id}").json()
        if status["state"] in {"succeeded", "failed", "cancelled"}:
            return status
        time.sleep(0.02)
    raise AssertionError(f"job {job_id} did not finish")


def test_gui_imaginary_flow_example(tmp_path):
    run_dir = _copy_sample(tmp_path)
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join([str(run_dir), *(str(path) for path in PACKAGE_SRC)]),
    }
    command = [
        *_flow_runner_command(),
        "plan.json",
        "--module",
        "flows",
        "--flow",
        "pipeline",
        "--log",
        "_out/runs",
    ]

    result = subprocess.run(
        command,
        cwd=run_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "flow pipeline: ok" in result.stdout
    assert "result:" in result.stdout

    verdict = json.loads(result.stdout.rsplit("result: ", 1)[1].strip())
    assert isinstance(verdict, list)
    assert len(verdict) == 2
    assert [Path(entry["report"]).parent.name for entry in verdict] == [
        "simulation_0",
        "simulation_1",
    ]
    assert all(entry["count"] > 0 for entry in verdict)
    assert all(entry["within_tolerance"] is True for entry in verdict)
    assert all(Path(entry["report"]).name == "report.json" for entry in verdict)
    assert all((run_dir / entry["report"]).is_file() for entry in verdict)

    logs = sorted((run_dir / "_out" / "runs").glob("*.jsonl"))
    assert len(logs) == 1
    records = RunLog.records(logs[0])
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "ok"


def test_gui_cli_accepts_the_sample_project_root(monkeypatch):
    """Exercise the README command without starting a network server."""
    from seq_ext_gui import cli

    captured = {}

    def fake_run(app, *, host, port):
        captured.update(app=app, host=host, port=port)

    monkeypatch.setattr(cli.uvicorn, "run", fake_run)
    cli.main(["--project-root", str(SAMPLE)])

    assert captured["host"] == "127.0.0.1"
    assert captured["port"] == 8765
    with TestClient(captured["app"]) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert Path(health.json()["project_root"]) == SAMPLE.resolve()

        tree = client.get("/api/tree")
        assert tree.status_code == 200
        paths = {entry["path"] for entry in tree.json()["entries"]}
        assert {"flows.py", "plan.json", "data"} <= paths


@pytest.mark.integration
def test_gui_sample_automatic_selection_planning_has_no_child_effects(tmp_path):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        # These are the discovery and evaluation requests issued by automatic
        # root selection; no resolve or execute request is involved.
        discovered = client.post("/api/discover", json={"flow_file": "flows.py"})
        assert discovered.status_code == 200
        body = discovered.json()
        assert body["ok"] is True, body
        assert {node["name"] for node in body["nodes"]} == {"pipeline", "inspect_pipeline"}

        planned = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": "pipeline", "expand_auto": False},
        )
        assert planned.status_code == 200
        initial = planned.json()
        assert initial["ok"] is True, initial
        assert initial["plan"]["schema"] == "flow-plan/4"
        assert initial["plan"]["nodes"] == []

        root_only = to_engine_plan(initial["plan"])
        root_only["overrides"] = [
            {
                "name": "pipeline",
                "path": ["pipeline"],
                "instance": 1,
                "auto_resolve": True,
            }
        ]
        composed = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": "pipeline", "plan": root_only},
        )
        assert composed.status_code == 200
        result = composed.json()
        assert result["ok"] is True, result
        assert result["flow_name"] == "pipeline"
        assert [(node["name"], node["instance"]) for node in result["plan"]["nodes"]] == [
            ("prepare_data", 1),
            ("simulate", 1),
            ("simulate", 2),
            ("postprocess", 1),
            ("postprocess", 2),
            ("gather", 1),
        ]
        params = {param["name"]: param for param in result["plan"]["parameters"]}
        assert set(params) == {"raw_path", "out_dir", "simulations"}
        assert params["simulations"]["type"] == "int"
        assert params["simulations"]["default"] == 2
        assert params["simulations"]["value"] == 2
        assert not result.get("resolved")
        assert all(
            "provisional" not in node and "resolved_value" not in node
            for node in result["plan"]["nodes"]
        )
        assert not (run_dir / "_out").exists()
        assert not list(run_dir.rglob("*.jsonl"))


@pytest.mark.integration
@pytest.mark.parametrize("flow_name", ["pipeline", "inspect_pipeline"])
def test_gui_sample_selection_replans_root_only_seed(tmp_path, flow_name):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        discovered = client.post("/api/discover", json={"flow_file": "flows.py"})
        assert discovered.status_code == 200
        discovered_body = discovered.json()
        assert discovered_body["ok"] is True, discovered_body
        fresh = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": flow_name, "expand_auto": False},
        )
        assert fresh.status_code == 200
        fresh_body = fresh.json()
        assert fresh_body["ok"] is True, fresh_body

        root_plan = to_engine_plan(fresh_body["plan"])
        assert root_plan["schema"] == "flow-plan/4"
        assert root_plan["nodes"] == []
        root_plan["overrides"] = [
            {
                "name": flow_name,
                "path": [flow_name],
                "instance": 1,
                "auto_resolve": True,
            }
        ]
        replanned = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": flow_name, "plan": root_plan},
        )
        assert replanned.status_code == 200
        result = replanned.json()
        assert result["ok"] is True, result
        assert result["flow_name"] == flow_name
        assert result["plan"]["nodes"]


@pytest.mark.integration
def test_gui_sample_branch_count_follows_simulations_and_executes(tmp_path):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        first = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": "pipeline", "expand_auto": False},
        )
        assert first.status_code == 200
        seed_plan = to_engine_plan(first.json()["plan"])
        simulations = next(
            param for param in seed_plan["parameters"] if param["name"] == "simulations"
        )
        simulations["value"] = 3
        seed_plan["overrides"] = [
            {
                "name": "pipeline",
                "path": ["pipeline"],
                "instance": 1,
                "auto_resolve": True,
            }
        ]
        replanned = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": "pipeline", "plan": seed_plan},
        )
        assert replanned.status_code == 200
        body = replanned.json()
        assert body["ok"] is True, body
        names = [node["name"] for node in body["plan"]["nodes"]]
        assert names.count("simulate") == 3
        assert names.count("postprocess") == 3
        assert names.count("gather") == 1
        changed = [param for param in body["plan"]["parameters"] if param["name"] == "simulations"]
        assert changed[0]["value"] == 3

        status = _execute_plan(client, to_engine_plan(body["plan"]))
        assert status["state"] == "succeeded", status
        run_result = status["result"]["run"]["result"]
        assert isinstance(run_result, list)
        assert len(run_result) == 3
        assert [Path(entry["report"]).parent.name for entry in run_result] == [
            "simulation_0",
            "simulation_1",
            "simulation_2",
        ]
        assert all((run_dir / entry["report"]).is_file() for entry in run_result)


@pytest.mark.integration
def test_gui_sample_forced_failure_records_retries_and_skips_downstream(tmp_path):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        plan = _pipeline_plan(client)
        failed = next(
            node for node in plan["nodes"] if node["name"] == "simulate" and node["instance"] == 1
        )
        plan["overrides"].append(
            {
                "name": failed["name"],
                "path": failed["path"],
                "instance": failed["instance"],
                "params": [{"name": "force_failure", "value": True}],
                "policy": {"retries": 2},
            }
        )

        status = _execute_plan(client, plan)
        assert status["state"] == "failed", status
        assert status["result"]["run"]["status"] == "error"

        logs = sorted(Path(status["log_dir"]).glob("*.jsonl"))
        assert len(logs) == 1
        records = RunLog.records(logs[0])
        attempts = [
            (record["attempt"], record["status"])
            for record in records
            if record["record"] == "node"
            and record["node"] == "simulate"
            and record["instance"] == 1
        ]
        assert attempts == [(1, "error"), (2, "error"), (3, "error")]
        downstream = [
            record["status"]
            for record in records
            if record["record"] == "node"
            and record["node"] == "postprocess"
            and record["instance"] == 1
        ]
        assert downstream == ["skipped"]
        assert records[-1]["record"] == "run_end" and records[-1]["status"] == "error"
        assert not (run_dir / "_out" / "simulation_0" / "simulation.json").exists()


@pytest.mark.integration
def test_gui_sample_shrinking_branches_cleans_only_owned_outputs(tmp_path):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        assert _execute_plan(client, _pipeline_plan(client, 4))["state"] == "succeeded"
        out_dir = run_dir / "_out"
        unknown = out_dir / "simulation_2" / "keep.txt"
        unknown.write_text("keep\n", encoding="utf-8")

        external = tmp_path / "external"
        external.mkdir()
        external_file = external / "keep.txt"
        external_file.write_text("keep\n", encoding="utf-8")
        linked = out_dir / "simulation_4"
        linked.symlink_to(external, target_is_directory=True)
        numeric_looking = out_dir / "simulation_²"
        numeric_looking.mkdir()
        numeric_file = numeric_looking / "keep.txt"
        numeric_file.write_text("keep\n", encoding="utf-8")

        assert _execute_plan(client, _pipeline_plan(client, 2))["state"] == "succeeded"
        assert not (out_dir / "simulation_3").exists()
        assert not (out_dir / "simulation_2" / "simulation.json").exists()
        assert not (out_dir / "simulation_2" / "report.json").exists()
        assert unknown.read_text(encoding="utf-8") == "keep\n"
        assert linked.is_symlink()
        assert external_file.read_text(encoding="utf-8") == "keep\n"
        assert numeric_file.read_text(encoding="utf-8") == "keep\n"
        assert all((out_dir / f"simulation_{index}").is_dir() for index in range(2))


@pytest.mark.integration
def test_gui_sample_domain_verdict_is_independent_of_execution_status(tmp_path):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        plan = _pipeline_plan(client)
        checked = next(
            node
            for node in plan["nodes"]
            if node["name"] == "postprocess" and node["instance"] == 1
        )
        plan["overrides"].append(
            {
                "name": checked["name"],
                "path": checked["path"],
                "instance": checked["instance"],
                "params": [{"name": "threshold", "value": 0.01}],
            }
        )

        status = _execute_plan(client, plan)
        assert status["state"] == "succeeded", status
        run = status["result"]["run"]
        assert run["status"] == "ok"
        first, second = run["result"]
        assert first["within_tolerance"] is False
        assert first["max_error"] > first["threshold"]
        assert second["within_tolerance"] is True
        report = json.loads((run_dir / first["report"]).read_text(encoding="utf-8"))
        assert report["within_tolerance"] is False


@pytest.mark.integration
def test_gui_sample_resolve_expands_and_resolves_one_branch(tmp_path):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        planned = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": "inspect_pipeline", "expand_auto": False},
        )
        assert planned.status_code == 200
        root_only = planned.json()
        assert root_only["ok"] is True, root_only
        assert root_only["plan"]["nodes"] == []
        opened = client.post(
            "/api/resolve",
            json={
                "flow_file": "flows.py",
                "flow_name": "inspect_pipeline",
                "plan": to_engine_plan(root_only["plan"]),
                "target": {
                    "name": "inspect_pipeline",
                    "path": ["inspect_pipeline"],
                    "instance": 1,
                },
            },
        )
        assert opened.status_code == 200
        initial = opened.json()
        assert initial["ok"] is True, initial
        initial_nodes = initial["plan"]["nodes"]
        assert [node["name"] for node in initial_nodes] == ["expand_branches"]
        assert {param["name"] for param in initial["plan"]["parameters"]} == {
            "raw_path",
            "out_dir",
            "simulations",
        }

        expand = initial_nodes[0]
        expanded_response = client.post(
            "/api/resolve",
            json={
                "flow_file": "flows.py",
                "flow_name": "inspect_pipeline",
                "plan": to_engine_plan(initial["plan"]),
                "target": {
                    "name": expand["name"],
                    "path": expand["path"],
                    "instance": expand["instance"],
                },
            },
        )
        assert expanded_response.status_code == 200
        expanded = expanded_response.json()
        assert expanded["ok"] is True, expanded
        assert expanded["mode"] == "resolve"
        expanded_nodes = expanded["plan"]["nodes"]
        assert len(expanded_nodes) == 7
        counts = {}
        for node in expanded_nodes:
            counts[node["name"]] = counts.get(node["name"], 0) + 1
        assert counts == {
            "expand_branches": 1,
            "prepare_data": 1,
            "simulate": 2,
            "postprocess": 2,
            "gather": 1,
        }
        assert not (run_dir / "_out" / "runs").exists()

        edited = to_engine_plan(expanded["plan"])
        simulate_one = next(
            node for node in edited["nodes"] if node["name"] == "simulate" and node["instance"] == 1
        )
        edited["overrides"] = [
            *edited.get("overrides", []),
            {
                "name": simulate_one["name"],
                "path": simulate_one["path"],
                "instance": simulate_one["instance"],
                "params": [{"name": "gain", "value": 0.5}],
            },
        ]
        target = {
            "name": simulate_one["name"],
            "path": simulate_one["path"],
            "instance": simulate_one["instance"],
        }
        resolved_response = client.post(
            "/api/resolve",
            json={
                "flow_file": "flows.py",
                "flow_name": "inspect_pipeline",
                "plan": edited,
                "target": target,
            },
        )
        assert resolved_response.status_code == 200
        resolved = resolved_response.json()
        assert resolved["ok"] is True, resolved
        assert resolved["mode"] == "resolve"
        assert len(resolved["plan"]["nodes"]) == 7
        resolved_sim_one = next(
            node
            for node in resolved["plan"]["nodes"]
            if node["name"] == "simulate" and node["instance"] == 1
        )
        resolved_gain = next(
            param for param in resolved_sim_one["params"] if param["name"] == "gain"
        )
        assert resolved_gain["value"] == {"$flow": "float", "value": "0.5"}

        snapshots = {(entry["name"], entry["instance"]): entry for entry in resolved["resolved"]}
        sim_one = snapshots[("simulate", 1)]
        assert sim_one["provisional"] is True
        assert isinstance(sim_one["value"], str)
        assert sim_one["value"].endswith("simulation_0/simulation.json")
        prepare = snapshots[("prepare_data", 1)]
        assert prepare["provisional"] is True
        sim_two = snapshots[("simulate", 2)]
        assert sim_two["provisional"] is False
        assert sim_two["value"] is None

        model = json.loads(
            (run_dir / "_out" / "simulation_0" / "simulation.json").read_text(encoding="utf-8")
        )
        assert model["model"]["gain"] == 0.5
        assert not (run_dir / "_out" / "simulation_1" / "simulation.json").exists()
