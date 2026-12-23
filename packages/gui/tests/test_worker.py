"""Worker subprocess protocol test."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from seq_ext_gui.contracts import ResolveTarget, WorkerRequest, WorkerResult, to_engine_plan
from seq_ext_gui.worker import _dispatch


def _run_worker(request: WorkerRequest, tmp_path: Path) -> WorkerResult:
    request_path = tmp_path / "request.json"
    result_path = tmp_path / "result.json"
    request_path.write_text(request.model_dump_json(by_alias=True), encoding="utf-8")

    repo_root = Path(__file__).resolve().parents[3]
    env = {**os.environ, "PYTHONPATH": str(repo_root / "packages" / "gui" / "src")}
    completed = subprocess.run(
        [sys.executable, "-m", "seq_ext_gui.worker", str(request_path), str(result_path)],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )

    assert completed.returncode == 0, completed.stderr
    return WorkerResult.model_validate_json(result_path.read_text(encoding="utf-8"))


def test_worker_cli_writes_a_parseable_result(tmp_path: Path, sample_project, sample_plan) -> None:
    request = WorkerRequest(
        mode="plan",
        flow_file=str(sample_project.flow),
        flow_name="root",
        plan=sample_plan,
        expand_auto=False,
    )
    result = _run_worker(request, tmp_path)
    assert result.ok, result.error
    assert result.mode == "plan"
    assert result.plan is not None
    assert result.plan["schema"] == "flow-plan/4"
    assert result.plan_synchronized is False
    document = to_engine_plan(result.plan)
    parameters = {param["name"]: param["value"] for param in document["parameters"]}
    assert parameters["n"] == 3
    assert "options" not in document
    scale_override = next(entry for entry in result.plan["overrides"] if entry["name"] == "scale")
    assert scale_override["policy"]["retries"] == 2


def test_worker_cli_dispatches_discovery(tmp_path: Path, sample_project) -> None:
    request = WorkerRequest(mode="discover", flow_file=str(sample_project.flow))

    result = _run_worker(request, tmp_path)

    assert result.ok, result.error
    assert result.mode == "discover"
    cards = {card.name: card for card in result.nodes}
    assert set(cards) == {"double", "root", "scale"}
    assert cards["scale"].signature == "(value: int, factor: int = 1) -> int"


def test_worker_cli_dispatches_resolve(tmp_path: Path, sample_project, sample_plan) -> None:
    request = WorkerRequest(
        mode="resolve",
        flow_file=str(sample_project.flow),
        flow_name="root",
        plan=sample_plan,
        target=ResolveTarget(name="scale", path=["root", "scale"], instance=1),
    )

    result = _run_worker(request, tmp_path)

    assert result.ok, result.error
    assert result.mode == "resolve"
    assert result.plan_synchronized is True
    assert result.plan is not None
    assert "provisional" not in result.plan["nodes"][0]
    by_identity = {(node.name, node.instance): node for node in result.resolved}
    assert by_identity[("scale", 1)].provisional is True
    assert by_identity[("scale", 1)].value == 0
    assert by_identity[("scale", 2)].provisional is False
    assert by_identity[("scale", 2)].value is None


def test_worker_dispatch_routes_resolve(sample_project, sample_plan) -> None:
    request = WorkerRequest(
        mode="resolve",
        flow_file=str(sample_project.flow),
        flow_name="root",
        plan=sample_plan,
    )

    result = _dispatch(request)

    assert result.ok, result.error
    assert result.mode == "resolve"
    assert result.plan is not None
    assert {(node.name, node.instance) for node in result.resolved} == {("root", 1)}


def test_worker_dispatch_rejects_an_unknown_mode(sample_project) -> None:
    request = WorkerRequest.model_construct(
        mode="bogus",
        flow_file=str(sample_project.flow),
    )

    with pytest.raises(ValueError, match="unknown worker mode"):
        _dispatch(request)
