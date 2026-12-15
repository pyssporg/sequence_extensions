"""Cancelling a run through a caller-owned stop event.

Run::

    python packages/flow/examples/cancel.py --out /tmp/cancel
"""

from __future__ import annotations

import argparse
import threading
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, node


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "_out" / "cancel"
    )
    args = parser.parse_args(argv)

    started = threading.Event()
    release = threading.Event()
    stop = threading.Event()

    @node
    def gated() -> str:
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
    def cancel_demo() -> dict:
        gate = gated.submit()
        return {"gate": gate, "after": after.submit(gate), "pending": pending.submit()}

    with FlowExecutor(max_workers=1, log=args.out / "runs") as flow:
        graph = flow.construct(cancel_demo)
        holder = {}

        def target():
            holder["run"] = flow.run(graph, cancel=stop)

        runner = threading.Thread(target=target, name="cancel-demo-runner")
        runner.start()
        if not started.wait(5):  # pragma: no cover
            raise AssertionError("gated node never started")
        stop.set()
        runner.join(5)
        if runner.is_alive():  # pragma: no cover
            raise AssertionError("cancelled run did not return promptly")
        release.set()

    run = holder["run"]
    records = RunLog.records(run.log)
    node_records = RunLog.filter(records, record="node")

    print(f"status:  {run.status}")
    print(f"nodes:   {[(r['node'], r['status']) for r in node_records]}")
    print(f"skipped: {[r['reason'] for r in node_records if r['status'] == 'skipped']}")
    print(f"log:     {run.log}")

    return {"run": run, "records": records, "nodes": node_records}


if __name__ == "__main__":
    main()
