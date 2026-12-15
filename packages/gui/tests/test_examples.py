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
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from seq_ext_gui.app import create_app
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
    assert verdict["count"] > 0
    assert verdict["report"].endswith("report.json")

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
def test_gui_sample_discovers_the_nodes_and_plans_pipeline(tmp_path):
    run_dir = _copy_sample(tmp_path)
    with TestClient(create_app(run_dir)) as client:
        discovered = client.post("/api/discover", json={"flow_file": "flows.py"})
        assert discovered.status_code == 200
        body = discovered.json()
        assert body["ok"] is True, body
        assert {node["name"] for node in body["nodes"]} == {
            "pipeline",
            "prepare_data",
            "simulate",
            "postprocess",
        }

        planned = client.post(
            "/api/evaluate",
            json={"flow_file": "flows.py", "flow_name": "pipeline"},
        )
        assert planned.status_code == 200
        result = planned.json()
        assert result["ok"] is True, result
        assert result["flow_name"] == "pipeline"
        assert [(node["name"], node["instance"]) for node in result["plan"]["nodes"]] == [
            ("prepare_data", 1),
            ("simulate", 1),
            ("postprocess", 1),
        ]
        assert {param["name"] for param in result["plan"]["parameters"]} == {
            "raw_path",
            "out_dir",
        }
