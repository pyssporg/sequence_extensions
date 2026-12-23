"""Small functions driving the committed ``plan.json`` through the headless API.

Each function takes its project directory, plan path, or log directory as an
argument and returns plain data.  The command-line entry point is
``packages/runner/examples/cli.py``.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType

from sequence_extensions.flow_runner.headless import (
    load_flow_module,
    require_plan_document,
    run_flow,
    select_flow,
)


def load_example_module(project_dir: Path) -> ModuleType:
    """Load the example flow module from ``project_dir``."""
    return load_flow_module(project_dir / "flows.py")


def load_plan(plan_path: Path) -> dict:
    """Read and gate the current ``flow-plan/4`` input."""
    return require_plan_document(json.loads(plan_path.read_text(encoding="utf-8")))


def plan_campaign(module: ModuleType, flow_name: str, document: dict, cwd: Path) -> dict:
    """Gate the plan without executing any node; return its summary."""
    planned = run_flow(
        module,
        flow_name=flow_name,
        document=document,
        cwd=cwd,
        plan_only=True,
        expand_auto=False,
    )
    return {
        "flow_name": flow_name,
        "plan_schema": planned.plan["schema"],
        "plan_nodes": len(planned.plan["nodes"]),
        "plan_only_run": planned.run,
    }


def execute_campaign(
    module: ModuleType, flow_name: str, document: dict, cwd: Path, log_dir: Path
) -> dict:
    """Run the campaign with its log under ``log_dir``; return the run summary."""
    executed = run_flow(module, flow_name=flow_name, document=document, cwd=cwd, log=log_dir)
    projection = executed.to_dict()
    run = projection["run"]
    return {
        "flow_name": flow_name,
        "status": run["status"],
        "result": run["result"],
        "log": run["log"],
        "projection_keys": sorted(projection),
    }


def run_demo(project_dir: Path, plan_path: Path, log_dir: Path) -> dict:
    """Plan and execute the campaign; return the combined demo summary."""
    module = load_example_module(project_dir)
    flow_name, _node = select_flow(module, "campaign")
    document = load_plan(plan_path)
    planned = plan_campaign(module, flow_name, document, project_dir)
    executed = execute_campaign(module, flow_name, document, project_dir, log_dir)
    return {**planned, **executed}
