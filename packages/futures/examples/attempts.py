"""GraphFuture attempt policy and cancellation.

Shows a per-attempt timeout, retries with retry_delay, on_attempt statuses
(ok/error/timeout/cancelled), guard rejection, GraphFuture.cancel() for a
pending node and for a running node with a dependent, and a brief process-mode
retry.

Run::

    python packages/futures/examples/attempts.py
"""

from __future__ import annotations

import tempfile
import threading
from concurrent.futures import CancelledError
from pathlib import Path

from sequence_extensions import GraphFuture, GraphPool


def _process_flaky(path, succeed_on):
    marker = Path(path)
    try:
        attempt = int(marker.read_text())
    except FileNotFoundError:
        attempt = 0
    attempt += 1
    marker.write_text(str(attempt))
    if attempt < succeed_on:
        raise RuntimeError(f"attempt {attempt} failed")
    return attempt


def main(argv=None):
    outcomes = {}

    # Retries with retry_delay; on_attempt reports error, error, ok.
    calls = []
    retry_statuses = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ValueError(f"attempt {len(calls)} failed")
        return len(calls)

    def record(attempt, status, error, duration):
        retry_statuses.append((attempt, status))

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(flaky, retries=2, retry_delay=0.01, on_attempt=record)
        outcomes["retried"] = pool.result(node, wait_timeout=5)
    outcomes["retry_statuses"] = retry_statuses

    # Timeout is per attempt: the first attempt times out, the second succeeds.
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    timeout_attempts = []
    timeout_statuses = []

    def slow_first():
        timeout_attempts.append(1)
        if len(timeout_attempts) == 1:
            started.set()
            release.wait(5)
            finished.set()
            return "late"
        return "ok"

    def record_timeout(attempt, status, error, duration):
        timeout_statuses.append((attempt, status, type(error).__name__ if error else None))

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(slow_first, timeout=0.05, retries=1, on_attempt=record_timeout)
        pool.bind(node)
        started.wait(5)
        outcomes["timeout_retry"] = pool.result(node, wait_timeout=5)
        release.set()
        finished.wait(5)
    outcomes["timeout_statuses"] = timeout_statuses

    # guard runs before result() blocks and may reject the wait.
    gate = threading.Event()
    reject = {"on": True}

    def guarded():
        gate.wait(5)
        return "released"

    def guard(node):
        if reject["on"]:
            raise RuntimeError("guard refused wait")

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(guarded, guard=guard).set_name("guarded")
        pool.bind(node)
        try:
            node.result(wait_timeout=1)
        except RuntimeError as exc:
            outcomes["guard_rejected"] = str(exc)
        reject["on"] = False
        gate.set()
        outcomes["guard_result"] = pool.result(node, wait_timeout=5)

    # Cancelling a pending node before dispatch means its body never runs.
    blocker_started = threading.Event()
    blocker_release = threading.Event()
    pending_ran = []

    def blocker():
        blocker_started.set()
        blocker_release.wait(5)
        return "blocked"

    with GraphPool(max_workers=1) as pool:
        running = GraphFuture(blocker).set_name("blocker")
        pool.bind(running)
        blocker_started.wait(5)
        pending = GraphFuture(lambda: pending_ran.append(1) or "ran").set_name("pending")
        pool.bind(pending)
        outcomes["pending_cancel"] = pending.cancel()
        outcomes["pending_cancelled"] = pending.cancelled()
        blocker_release.set()
        outcomes["blocker"] = pool.result(running, wait_timeout=5)
    outcomes["pending_ran"] = bool(pending_ran)

    # Cancelling a running node reports "cancelled", discards the late result,
    # stops retries, and cancels its dependent through the dependency cascade.
    run_started = threading.Event()
    run_release = threading.Event()
    run_finished = threading.Event()
    cancel_statuses = []
    runs = []

    def long_body():
        runs.append(1)
        run_started.set()
        run_release.wait(5)
        run_finished.set()
        return "late-result"

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(
            long_body,
            retries=3,
            on_attempt=lambda attempt, status, error, duration: cancel_statuses.append(
                (attempt, status)
            ),
        ).set_name("long")
        dependent = GraphFuture(lambda value: value, node).set_name("dependent")
        pool.bind(dependent)
        run_started.wait(5)
        outcomes["running_cancel"] = node.cancel()
        outcomes["node_cancelled"] = node.cancelled()
        outcomes["dependent_cancelled"] = dependent.cancelled()
        try:
            node.result(wait_timeout=1)
        except CancelledError:
            outcomes["running_result"] = "CancelledError"
        run_release.set()
        run_finished.wait(5)
    outcomes["cancel_statuses"] = cancel_statuses
    outcomes["runs"] = len(runs)

    # Process mode briefly: the same attempt policy crosses into a child.
    with tempfile.TemporaryDirectory() as tmp:
        counter = Path(tmp) / "attempts"
        process_statuses = []
        with GraphPool(max_workers=1) as pool:
            node = GraphFuture(
                _process_flaky,
                str(counter),
                2,
                process=True,
                retries=1,
                on_attempt=lambda attempt, status, error, duration: process_statuses.append(
                    (attempt, status)
                ),
            )
            outcomes["process_retry"] = pool.result(node, wait_timeout=30)
        outcomes["process_statuses"] = process_statuses

    print("retried:         ", outcomes["retried"])
    print("retry statuses:  ", outcomes["retry_statuses"])
    print("timeout retry:   ", outcomes["timeout_retry"])
    print("timeout statuses:", outcomes["timeout_statuses"])
    print("guard:           ", outcomes["guard_rejected"], "->", outcomes["guard_result"])
    print("pending cancel:  ", outcomes["pending_cancel"], "ran:", outcomes["pending_ran"])
    print(
        "running cancel:  ",
        outcomes["running_cancel"],
        outcomes["node_cancelled"],
        outcomes["dependent_cancelled"],
        outcomes["running_result"],
    )
    print("cancel statuses: ", outcomes["cancel_statuses"])
    print("process retry:   ", outcomes["process_retry"], outcomes["process_statuses"])
    return outcomes


if __name__ == "__main__":
    main()
