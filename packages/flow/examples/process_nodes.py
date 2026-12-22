"""CPU-bound fan-out with process-backed node attempts."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


@node
def burn(limit: int) -> int:
    total = 0
    for value in range(limit):
        total += value * value
    return total


@node
def cpu_campaign(sizes: list[int]) -> list[int]:
    return gather([burn(size) for size in sizes])


def process_workers_example(
    out_dir: Path,
    *,
    workers: int = 2,
    size: int = 400_000,
    tasks: int = 4,
) -> dict:
    """Run each submitted attempt in a fresh spawn child."""
    out_dir = Path(out_dir)
    sizes = [size] * tasks
    with FlowExecutor(process_workers=workers, log=out_dir / "runs") as flow:
        run = flow.run(flow.construct(flow.lazy_root(cpu_campaign, sizes), expand=True))
    records = RunLog.records(run.log)
    burn_records = RunLog.filter(records, record="node", node="burn")
    return {
        "burn_attempts": len(burn_records),
        "log": str(run.log),
        "record_count": len(records),
        "result": run.result,
        "status": run.status,
        "workers": sorted({record["worker"] for record in burn_records}),
    }
