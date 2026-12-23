"""The runnable runner example is part of the test suite.

The plan-file example under ``packages/runner/examples/flow_runner/`` is
executed through the installed runner CLI and checked against the behaviour
the README promises.  If the example drifts from the runner, this test fails
before the documentation can rot.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from sequence_extensions.flow import RunLog

REPO_ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = REPO_ROOT / "packages"
PACKAGE_SRC = [
    REPO_ROOT / "packages" / package / "src"
    for package in ("ext", "futures", "flow", "runner", "gui", "umbrella")
]
FLOW_RUNNER = Path(sys.executable).with_name("flow-runner")


def _flow_runner_command():
    """Prefer the installed console script; fall back to the module entry."""
    if FLOW_RUNNER.exists():
        return [str(FLOW_RUNNER)]
    return [sys.executable, "-m", "sequence_extensions.flow_runner"]


def test_flow_runner_example(tmp_path):
    run_dir = tmp_path / "flow_runner"
    shutil.copytree(
        EXAMPLES / "runner" / "examples" / "flow_runner",
        run_dir,
        ignore=shutil.ignore_patterns("_out", "__pycache__"),
    )
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join([str(run_dir), *(str(path) for path in PACKAGE_SRC)]),
    }
    runner = _flow_runner_command()

    listed = subprocess.run(
        [*runner, "--module", "flows", "--list"],
        cwd=run_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert listed.returncode == 0, listed.stderr
    assert "flows in flows:" in listed.stdout
    assert "campaign" in listed.stdout
    assert "Run every case through simulate and evaluate" in listed.stdout

    result = subprocess.run(
        [
            *runner,
            "plan.json",
            "--module",
            "flows",
            "--flow",
            "campaign",
            "--log",
            "_out/runs",
        ],
        cwd=run_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "flow campaign: ok" in result.stdout
    assert "result:" in result.stdout

    verdict = json.loads(result.stdout.rsplit("result: ", 1)[1].strip())
    assert verdict == {"cases": 4, "passed": 2, "mean": 1.565}

    logs = sorted((run_dir / "_out" / "runs").glob("*.jsonl"))
    assert len(logs) == 1
    records = RunLog.records(logs[0])
    assert records[-1]["record"] == "run_end" and records[-1]["status"] == "ok"
    retried = RunLog.filter(records, record="node", node="simulate", status="error")
    assert len(retried) == 4
    assert len(list((run_dir / "_out" / "markers").glob("*.failed-once"))) == 4

    # A second, direct rerun must clear the one-shot markers and retry again.
    rerun = subprocess.run(
        [
            *runner,
            "plan.json",
            "--module",
            "flows",
            "--flow",
            "campaign",
            "--log",
            "_out/runs",
        ],
        cwd=run_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert rerun.returncode == 0, rerun.stderr
    assert "flow campaign: ok" in rerun.stdout
    rerun_verdict = json.loads(rerun.stdout.rsplit("result: ", 1)[1].strip())
    assert rerun_verdict == {"cases": 4, "passed": 2, "mean": 1.565}

    logs = sorted((run_dir / "_out" / "runs").glob("*.jsonl"))
    assert len(logs) == 2
    for log in logs:
        records = RunLog.records(log)
        assert records[-1]["record"] == "run_end" and records[-1]["status"] == "ok"
        retried = RunLog.filter(records, record="node", node="simulate", status="error")
        assert len(retried) == 4
    assert len(list((run_dir / "_out" / "markers").glob("*.failed-once"))) == 4


def _load_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_headless_demo_example(tmp_path, capsys):
    run_dir = tmp_path / "flow_runner"
    shutil.copytree(
        EXAMPLES / "runner" / "examples" / "flow_runner",
        run_dir,
        ignore=shutil.ignore_patterns("_out", "__pycache__"),
    )
    demo = _load_script(
        "headless_demo_example",
        EXAMPLES / "runner" / "examples" / "flow_runner" / "headless_demo.py",
    )
    cli = _load_script("runner_examples_cli", EXAMPLES / "runner" / "examples" / "cli.py")

    module = demo.load_example_module(run_dir)
    document = demo.load_plan(run_dir / "plan.json")
    assert document["schema"] == "flow-plan/4"
    planned = demo.plan_campaign(module, "campaign", document, run_dir)
    assert planned == {
        "flow_name": "campaign",
        "plan_schema": "flow-plan/4",
        "plan_nodes": 10,
        "plan_only_run": None,
    }
    assert not (run_dir / "_out").exists()

    returned = cli.main(["--project-dir", str(run_dir)])
    printed = capsys.readouterr().out

    assert returned["flow_name"] == "campaign"
    assert returned["plan_schema"] == "flow-plan/4"
    assert returned["plan_nodes"] == 10
    assert returned["plan_only_run"] is None
    assert returned["status"] == "ok"
    assert returned["result"] == {"cases": 4, "passed": 2, "mean": 1.565}
    assert returned["projection_keys"] == ["flow_name", "plan", "run"]
    log = Path(returned["log"])
    assert log.is_file() and log.parent == (run_dir / "_out" / "runs").resolve()

    for line in (
        "flow: campaign",
        "plan schema: flow-plan/4",
        "plan nodes: 10",
        "plan_only run: None",
        "run status: ok",
        'result: {"cases": 4, "mean": 1.565, "passed": 2}',
        "projection keys: flow_name, plan, run",
    ):
        assert line in printed
    assert len(list((run_dir / "_out" / "sims").glob("*.json"))) == 4
    assert len(list((run_dir / "_out" / "markers").glob("*.failed-once"))) == 4
    assert len(list((run_dir / "_out" / "runs").glob("*.jsonl"))) == 1
