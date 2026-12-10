"""The runnable runner example is part of the test suite.

The plan-file example under ``packages/runner/examples/flow_runner/`` is
executed through the installed runner CLI and checked against the behaviour
the README promises.  If the example drifts from the runner, this test fails
before the documentation can rot.
"""

from __future__ import annotations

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
    for package in ("ext", "graph", "flow", "runner", "gui", "umbrella")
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
