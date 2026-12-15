"""Reading a run log: records, filter, summarize — and reference mode.

Run::

    python packages/flow/examples/run_log.py --out /tmp/run-log
"""

from __future__ import annotations

import argparse
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


@node
def square(value: int) -> int:
    return value * value


@node
def collect(values: list[int]) -> dict:
    futures = [square.submit(value) for value in values]
    return gather({"values": futures, "count": len(values)})


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "_out" / "run-log"
    )
    args = parser.parse_args(argv)

    values = list(range(6))
    with FlowExecutor(log=args.out / "first", fixed_clock=True, name="log_demo") as flow:
        first = flow.run(flow.construct(collect, values))
    with FlowExecutor(log=args.out / "second", fixed_clock=True, name="log_demo") as flow:
        second = flow.run(flow.construct(collect, values))

    first_log = first.log
    second_log = second.log
    byte_identical = first_log.read_bytes() == second_log.read_bytes()
    first_records = RunLog.records(first_log)
    second_records = RunLog.records(second_log)
    records_equal = first_records == second_records

    records = RunLog.records(first_log)
    ok_records = RunLog.filter(records, record="node", status="ok")
    squares = RunLog.filter(records, node="square")
    summary = RunLog.summarize(first_log)

    with FlowExecutor(log=args.out / "summary", summary=True, name="summary_demo") as flow:
        summary_run = flow.run(flow.construct(collect, list(range(20))))
    summary_record = RunLog.filter(summary_run.log, record="node", node="collect")[0]
    summary_args = summary_record["args"][0]

    with FlowExecutor(log=None, name="quiet") as flow:
        quiet = flow.run(flow.construct(collect, [1, 2]))

    print(f"fixed logs byte-identical: {byte_identical}")
    print(f"records equal:            {records_equal}")
    print(f"records:                  {len(records)}")
    print(f"ok node records:          {len(ok_records)}")
    print(f"square records:           {len(squares)}")
    print(f"summary:                  {summary['run_id']} {summary['status']}")
    print(f"summary-mode args:        {summary_args}")
    print(f"quiet log:                {quiet.log}")

    return {
        "identical": byte_identical,
        "records_equal": records_equal,
        "records": records,
        "ok_records": ok_records,
        "squares": squares,
        "summary": summary,
        "summary_args": summary_args,
        "quiet_log": quiet.log,
    }


if __name__ == "__main__":
    main()
