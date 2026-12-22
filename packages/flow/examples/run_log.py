"""Run-log reading: records, filter, summarize, fixed clock, summary, disabled."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


@node
def square(value: int) -> int:
    return value * value


@node
def collect(values: list[int]) -> dict:
    futures = [square(value) for value in values]
    return gather({"values": futures, "count": len(values)})


def fixed_clock_logs(out_dir: Path, *, workers: int = 1, count: int = 6) -> dict:
    """Run the same flow twice with fixed_clock and compare plain log bytes."""
    out_dir = Path(out_dir)
    values = list(range(count))
    with FlowExecutor(
        max_workers=workers, log=out_dir / "first", fixed_clock=True, name="log_demo"
    ) as flow:
        first = flow.run(flow.construct(flow.lazy_root(collect, values), expand=True))
    with FlowExecutor(
        max_workers=workers, log=out_dir / "second", fixed_clock=True, name="log_demo"
    ) as flow:
        second = flow.run(flow.construct(flow.lazy_root(collect, values), expand=True))
    first_records = RunLog.records(first.log)
    second_records = RunLog.records(second.log)
    return {
        "byte_identical": first.log.read_bytes() == second.log.read_bytes(),
        "logs": [str(first.log), str(second.log)],
        "record_count": len(first_records),
        "records_equal": first_records == second_records,
        "run_id": first.run_id,
        "status": first.status,
    }


def read_run_log(out_dir: Path, *, workers: int = 1, count: int = 6) -> dict:
    """Read a real run log with records, filter, and summarize."""
    out_dir = Path(out_dir)
    with FlowExecutor(
        max_workers=workers, log=out_dir / "runs", fixed_clock=True, name="log_demo"
    ) as flow:
        run = flow.run(flow.construct(flow.lazy_root(collect, list(range(count))), expand=True))
    records = RunLog.records(run.log)
    ok_records = RunLog.filter(records, record="node", status="ok")
    squares = RunLog.filter(run.log, node="square")
    summary = RunLog.summarize(run.log)
    return {
        "first_record": records[0]["record"],
        "last_record": records[-1]["record"],
        "log": str(run.log),
        "ok_node_records": len(ok_records),
        "record_count": len(records),
        "square_records": len(squares),
        "summary": summary,
    }


def summary_mode_log(out_dir: Path, *, workers: int = 1, count: int = 20) -> dict:
    """Run with summary=True so large containers log counts."""
    out_dir = Path(out_dir)
    with FlowExecutor(
        max_workers=workers, log=out_dir / "summary", summary=True, name="summary_demo"
    ) as flow:
        run = flow.run(flow.construct(flow.lazy_root(collect, list(range(count))), expand=True))
    record = RunLog.filter(run.log, record="node", node="collect")[0]
    return {
        "log": str(run.log),
        "status": run.status,
        "summary_args": record["args"][0],
    }


def disabled_log(*, workers: int = 1, count: int = 2) -> dict:
    """Run with log=None so no file is written."""
    with FlowExecutor(max_workers=workers, log=None, name="quiet") as flow:
        run = flow.run(flow.construct(flow.lazy_root(collect, list(range(count))), expand=True))
    return {"log": run.log, "result": run.result, "status": run.status}
