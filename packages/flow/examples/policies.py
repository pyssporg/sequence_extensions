"""Retries, timeouts, policy override, and the failure account."""

from __future__ import annotations

import time
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node


def _count(counter: Path) -> int:
    attempt = int(counter.read_text(encoding="utf-8")) + 1
    counter.write_text(str(attempt), encoding="utf-8")
    return attempt


def _statuses(log, node_name: str) -> list[str]:
    records = RunLog.filter(log, record="node", node=node_name)
    return [record["status"] for record in records]


def _policy_record(log, node_name: str) -> dict:
    record = RunLog.filter(log, record="node", node=node_name)[0]
    return record["policy"]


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
    return flaky(counter)


@node
def defaults_root(counter: Path) -> int:
    return defaulted(counter)


@node
def timeout_root() -> str:
    return too_slow()


@node
def failing_root() -> list:
    bad = explode()
    return gather([consume(bad)])


def retry_example(out_dir: Path, *, workers: int = 1) -> dict:
    """Run an explicit @node(retries=2) policy through retries."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    counter = out_dir / "retry-counter"
    counter.write_text("0", encoding="utf-8")
    with FlowExecutor(max_workers=workers, log=out_dir / "retry") as flow:
        run = flow.run(flow.construct(flow.lazy_root(retry_root, counter), expand=True))
    return {
        "log": str(run.log),
        "policy": _policy_record(run.log, "flaky"),
        "result": run.result,
        "statuses": _statuses(run.log, "flaky"),
    }


def policy_override_example(out_dir: Path, *, workers: int = 1) -> dict:
    """Override a node's policy through flow.override(..., policy=...)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    counter = out_dir / "defaults-counter"
    counter.write_text("0", encoding="utf-8")
    with FlowExecutor(max_workers=workers, log=out_dir / "defaults") as flow:
        graph = flow.construct(flow.lazy_root(defaults_root, counter), expand=True)
        flow.override(
            graph,
            graph.find("defaulted"),
            policy={"retries": 1, "retry_delay_seconds": 0.01},
        )
        run = flow.run(graph)
    return {
        "log": str(run.log),
        "policy": _policy_record(run.log, "defaulted"),
        "result": run.result,
        "statuses": _statuses(run.log, "defaulted"),
    }


def timeout_example(out_dir: Path, *, workers: int = 1) -> dict:
    """Run a node whose timeout raises TimeoutError and logs timeout."""
    out_dir = Path(out_dir)
    with FlowExecutor(max_workers=workers, log=out_dir / "timeout") as flow:
        try:
            flow.run(flow.construct(flow.lazy_root(timeout_root), expand=True))
        except TimeoutError as exc:
            run = getattr(exc, "run", None)
            return {
                "error": type(exc).__name__,
                "log": None if run is None else str(run.log),
                "node": "too_slow",
                "statuses": [] if run is None else _statuses(run.log, "too_slow"),
            }
    return {"error": None, "log": None, "node": "too_slow", "statuses": []}


def failure_example(out_dir: Path, *, workers: int = 1) -> dict:
    """Raise a node failure and read the skipped dependent record."""
    out_dir = Path(out_dir)
    with FlowExecutor(max_workers=workers, log=out_dir / "failure") as flow:
        try:
            flow.run(flow.construct(flow.lazy_root(failing_root), expand=True))
        except ValueError as exc:
            run = exc.run
            skipped = RunLog.filter(run.log, record="node", status="skipped")
            return {
                "error": str(exc),
                "failed_nodes": [list(path) for path in run.failed_nodes],
                "log": str(run.log),
                "run_status": run.status,
                "skip_reason": skipped[0]["reason"] if skipped else None,
            }
    return {
        "error": None,
        "failed_nodes": [],
        "log": None,
        "run_status": None,
        "skip_reason": None,
    }
