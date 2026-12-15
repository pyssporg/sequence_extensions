"""Retries, timeouts, policy override, and the failure account.

Run::

    python packages/flow/examples/policies.py --out /tmp/policies
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


def _count(counter: Path) -> int:
    attempt = int(counter.read_text(encoding="utf-8")) + 1
    counter.write_text(str(attempt), encoding="utf-8")
    return attempt


@node(retries=2, retry_delay_seconds=0.01)
def flaky(counter: Path) -> int:
    attempt = _count(counter)
    if attempt < 3:
        raise RuntimeError(f"transient failure {attempt}")
    return attempt


@node
def defaulted(counter: Path) -> int:
    attempt = _count(counter)
    if attempt < 2:
        raise RuntimeError("first attempt fails")
    return attempt


@node(timeout=0.05)
def too_slow() -> str:
    time.sleep(0.3)
    return "never returned"


@node
def explode() -> int:
    raise ValueError("deliberate failure")


@node
def consume(value: int) -> int:
    return value + 1


@node
def retry_root(counter: Path) -> int:
    return flaky.submit(counter)


@node
def defaults_root(counter: Path) -> int:
    return defaulted.submit(counter)


@node
def timeout_root() -> str:
    return too_slow.submit()


@node
def failing_root() -> list:
    bad = explode.submit()
    return gather([consume.submit(bad)])


def _statuses(log, node_name: str) -> list[str]:
    records = RunLog.filter(log, record="node", node=node_name)
    return [record["status"] for record in records]


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "_out" / "policies"
    )
    args = parser.parse_args(argv)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    retry_counter = out / "retry-counter"
    retry_counter.write_text("0", encoding="utf-8")
    with FlowExecutor(log=out / "retry") as flow:
        graph = flow.construct(retry_root, retry_counter)
        retry_run = flow.run(graph)

    defaults_counter = out / "defaults-counter"
    defaults_counter.write_text("0", encoding="utf-8")
    with FlowExecutor(log=out / "defaults") as flow:
        graph = flow.construct(defaults_root, defaults_counter)
        flow.override(
            graph,
            graph.find("defaulted"),
            policy={"retries": 1, "retry_delay_seconds": 0.01},
        )
        defaults_run = flow.run(graph)

    try:
        with FlowExecutor(log=out / "timeout") as flow:
            flow.run(flow.construct(timeout_root))
    except TimeoutError as exc:
        run = getattr(exc, "run", None)
        timeout_result = {
            "error": type(exc).__name__,
            "node": "too_slow",
            "statuses": _statuses(run.log, "too_slow") if run is not None else [],
        }
    else:  # pragma: no cover
        raise AssertionError("too_slow should have timed out")

    try:
        with FlowExecutor(log=out / "failure") as flow:
            flow.run(flow.construct(failing_root))
    except ValueError as exc:
        skipped = RunLog.filter(exc.run.log, record="node", status="skipped")
        failure_result = {
            "error": str(exc),
            "run_status": exc.run.status,
            "skip_reason": skipped[0]["reason"] if skipped else None,
        }
    else:  # pragma: no cover
        raise AssertionError("failing_root should have failed")

    print(f"retries:     {_statuses(retry_run.log, 'flaky')} -> {retry_run.result}")
    print(f"override:    {_statuses(defaults_run.log, 'defaulted')} -> {defaults_run.result}")
    print(f"timeout:     {timeout_result}")
    print(f"failure:     {failure_result}")

    return {
        "retry": {"result": retry_run.result, "statuses": _statuses(retry_run.log, "flaky")},
        "defaults": {
            "result": defaults_run.result,
            "statuses": _statuses(defaults_run.log, "defaulted"),
        },
        "timeout": timeout_result,
        "failure": failure_result,
    }


if __name__ == "__main__":
    main()
