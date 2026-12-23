"""Current override/exploration save/load and unsupported-version refusal."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog

from .definitions import campaign


def save_and_load_plan(
    out_dir: Path,
    *,
    workers: int = 1,
    limit: int = 2,
) -> dict:
    """Strictly restore a snapshot, resolve after an override, export, and run fresh."""
    out_dir = Path(out_dir)
    plan_path = out_dir / "inspection-plan.json"
    with FlowExecutor(max_workers=workers, log=out_dir / "runs") as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit))
        flow.resolve(graph, graph._root)
        known = flow.export_plan(graph, plan_path)

        loaded = flow.construct(flow.lazy_root(campaign, plan=plan_path), plan=plan_path)
        strict_round_trip = flow.export_plan(loaded)
        flow.override(loaded, loaded.find("expand"), auto_resolve=True)
        flow.resolve(loaded, loaded.find("expand"))
        plan = flow.export_plan(loaded, plan_path)
        loaded_run = flow.run(loaded)
    records = RunLog.records(loaded_run.log)
    return {
        "auto_resolve_nodes": [entry["name"] for entry in plan["nodes"] if entry["auto_resolve"]],
        "enlarged": len(plan["nodes"]) > len(known["nodes"]),
        "known_returned": known["returned"],
        "loaded_result": loaded_run.result,
        "loaded_status": loaded_run.status,
        "log": str(loaded_run.log),
        "plan_path": str(plan_path),
        "real_root": plan["root"]["name"],
        "record_count": len(records),
        "schema": plan["schema"],
        "strict_round_trip": strict_round_trip == known,
    }


def plan_validation_refusal(*, workers: int = 1, limit: int = 2) -> dict:
    """Show the strict current-version refusal for a bad schema."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit))
        bad = flow.export_plan(graph)
        bad["schema"] = "flow-plan/2"
        try:
            flow.construct(flow.lazy_root(campaign, plan=bad), plan=bad)
        except ValueError as exc:
            error = str(exc)
        else:
            error = None
    return {"error": error, "schema": bad["schema"]}


def read_only_param_refusal(*, workers: int = 1, limit: int = 2) -> dict:
    """Show the override refusal for a code-bound read-only parameter."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit))
        flow.resolve(graph, graph._root)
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
