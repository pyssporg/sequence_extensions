"""Cancelling a run through a caller-owned stop event."""

from __future__ import annotations

import threading
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


@node
def gated(started: threading.Event, release: threading.Event) -> str:
    started.set()
    release.wait(5)
    return "released"


@node
def pending() -> str:
    return "never started"


@node
def after(value: str) -> str:
    return f"after {value}"


@node
def cancel_demo(started: threading.Event, release: threading.Event) -> dict:
    gate = gated(started, release)
    return gather(
        {
            "after": after(gate),
            "gate": gate,
            "pending": pending(),
        }
    )


def cancel_run(out_dir: Path, *, workers: int = 1) -> dict:
    """Cancel a run through a caller-owned threading.Event."""
    out_dir = Path(out_dir)
    started = threading.Event()
    release = threading.Event()
    stop = threading.Event()
    with FlowExecutor(max_workers=workers, log=out_dir / "runs") as flow:
        graph = flow.construct(flow.lazy_root(cancel_demo, started, release), expand=True)
        holder = {}

        def target():
            holder["run"] = flow.run(graph, cancel=stop)

        runner = threading.Thread(target=target, name="cancel-demo-runner")
        runner.start()
        if not started.wait(5):  # pragma: no cover
            stop.set()
            release.set()
            runner.join(5)
            raise RuntimeError("gated node never started")
        stop.set()
        runner.join(5)
        release.set()
    run = holder["run"]
    records = RunLog.records(run.log)
    node_records = RunLog.filter(records, record="node")
    return {
        "log": str(run.log),
        "nodes": [(record["node"], record["status"]) for record in node_records],
        "record_count": len(records),
        "result": run.result,
        "run_end_status": records[-1]["status"],
        "skipped": [record["reason"] for record in node_records if record["status"] == "skipped"],
        "status": run.status,
    }
