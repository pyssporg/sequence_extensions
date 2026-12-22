"""flow-plan/3 inspection and value exports, save/load, and refusals."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog

from .definitions import campaign


def _node_entry(document: dict, name: str) -> dict:
    return next(entry for entry in document["nodes"] if entry["name"] == name)


def _param_value(entry: dict, name: str):
    param = next(item for item in entry["params"] if item["name"] == name)
    return param.get("value")


def export_inspection_and_values(
    *,
    workers: int = 1,
    limit: int = 2,
    new_limit: int = 3,
) -> dict:
    """Export the inspection plan, override expand, and export values."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit), expand=True)
        inspection = flow.export_plan(graph)
        before_values = flow.export_plan(graph, values=True)
        expand = graph.find("expand")
        flow.override(graph, expand, params={"limit": new_limit})
        after_values = flow.export_plan(graph, values=True)
    before_entry = _node_entry(before_values, "expand")
    after_entry = _node_entry(after_values, "expand")
    return {
        "after_limit": _param_value(after_entry, "limit"),
        "before_limit": _param_value(before_entry, "limit"),
        "inspection_has_values": any(
            "value" in param for entry in inspection["nodes"] for param in entry["params"]
        ),
        "inspection_nodes": [entry["name"] for entry in inspection["nodes"]],
        "schema": inspection["schema"],
        "values_has_values": any(
            "value" in param for entry in before_values["nodes"] for param in entry["params"]
        ),
    }


def save_and_load_plan(
    out_dir: Path,
    *,
    workers: int = 1,
    limit: int = 2,
) -> dict:
    """Resolve a marked frontier, export the plan, load it, and run it."""
    out_dir = Path(out_dir)
    plan_path = out_dir / "inspection-plan.json"
    with FlowExecutor(max_workers=workers, log=out_dir / "runs") as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit), expand=True)
        flow.enable_auto_resolve(graph, graph.find("expand"))
        flow.resolve(graph)
        plan = flow.export_plan(graph, plan_path)
        loaded = flow.construct(
            flow.lazy_root(campaign, plan=plan_path), plan=plan_path, expand=True
        )
        flow.resolve(loaded)
        loaded_run = flow.run(loaded)
    records = RunLog.records(loaded_run.log)
    return {
        "auto_resolve_nodes": [entry["name"] for entry in plan["nodes"] if entry["auto_resolve"]],
        "has_node_values": any(
            "value" in param for entry in plan["nodes"] for param in entry["params"]
        ),
        "loaded_result": loaded_run.result,
        "loaded_status": loaded_run.status,
        "log": str(loaded_run.log),
        "plan_path": str(plan_path),
        "record_count": len(records),
        "schema": plan["schema"],
    }


def plan_validation_refusal(*, workers: int = 1, limit: int = 2) -> dict:
    """Show the strict flow-plan/3 validation refusal for a bad schema."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit), expand=True)
        bad = flow.export_plan(graph)
        bad["schema"] = "flow-plan/2"
        try:
            flow.construct(
                flow.lazy_root(campaign, plan=bad), plan=bad, expand=True
            )
        except ValueError as exc:
            error = str(exc)
        else:
            error = None
    return {"error": error, "schema": bad["schema"]}


def read_only_param_refusal(*, workers: int = 1, limit: int = 2) -> dict:
    """Show the override refusal for a code-bound read-only parameter."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit), expand=True)
        flow.enable_auto_resolve(graph, graph.find("expand"))
        flow.resolve(graph)
        prepare = graph.find("prepare", instance=1)
        try:
            flow.override(graph, prepare, params={"case": "other"})
        except ValueError as exc:
            error = str(exc)
        else:
            error = None
    return {"error": error, "params": prepare.params}
