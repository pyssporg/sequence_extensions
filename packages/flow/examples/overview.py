"""IMP-040 graph/executor split overview: construct, inspect, export, and run."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog

from .definitions import campaign


def overview(
    out_dir: Path,
    *,
    workers: int = 1,
    limit: int = 2,
    epochs: int = 5,
) -> dict:
    """Construct, resolve, find, transient-resolve, override, export, and run."""
    out_dir = Path(out_dir)
    with FlowExecutor(max_workers=workers, log=out_dir / "runs") as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit, 3))
        flow.resolve(graph, graph._root)
        flow.resolve(graph)
        train = graph.find("train", instance=1)
        snapshot = flow.resolve(graph, train)
        transient_provisional = train in snapshot
        flow.enable_auto_resolve(graph, train)
        flow.override(graph, None, params={"epochs": epochs})
        flow.resolve(graph)
        plan_path = out_dir / "inspection-plan.json"
        plan = flow.export_plan(graph, plan_path)
        run = flow.run(graph)
    records = RunLog.records(run.log)
    return {
        "auto_resolve": train.auto_resolve,
        "epochs": graph._root.params["epochs"],
        "log": str(run.log),
        "nodes": [entry["name"] for entry in plan["nodes"]],
        "plan_path": str(plan_path),
        "record_count": len(records),
        "result": run.result,
        "run_end_status": records[-1]["status"],
        "schema": plan["schema"],
        "status": run.status,
        "transient_provisional": transient_provisional,
    }
