"""CPU-bound fan-out with process-backed node attempts.

Run::

    python packages/flow/examples/process_nodes.py --out /tmp/process-nodes
"""

from __future__ import annotations

import argparse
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
    return gather([burn.submit(size) for size in sizes])


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "_out" / "process-nodes"
    )
    parser.add_argument("--size", type=int, default=400_000)
    args = parser.parse_args(argv)

    sizes = [args.size] * 4
    with FlowExecutor(process_workers=2, log=args.out / "runs") as flow:
        graph = flow.construct(cpu_campaign, sizes)
        run = flow.run(graph)

    workers = sorted(
        {record["worker"] for record in RunLog.filter(run.log, record="node", node="burn")}
    )
    print(f"status:  {run.status}")
    print(f"results: {run.result}")
    print(f"workers: {workers}")
    print(f"log:     {run.log}")

    return {"run": run, "result": run.result, "workers": workers, "log": str(run.log)}


if __name__ == "__main__":
    main()
