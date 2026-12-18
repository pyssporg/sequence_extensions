"""RecursiveFuture attempt policy and cancellation: one small function per behaviour.

Each function returns a plain value or dict and owns no output directory.  The
command-line runner is ``cli.py``.
"""

from __future__ import annotations

import threading
from concurrent.futures import CancelledError
from pathlib import Path

from sequence_extensions import RecursiveFuture, RecursivePool


def _process_flaky(path, succeed_on):
    """Module-level picklable helper: count attempts on disk and fail until target."""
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


def retry_with_on_attempt(failures=2, retries=2, retry_delay=0.01):
    """Retry a flaky body and report each attempt through ``on_attempt``."""
    calls = []
    statuses = []

    def flaky():
        calls.append(1)
        if len(calls) <= failures:
            raise ValueError(f"attempt {len(calls)} failed")
        return len(calls)

    def record(attempt, status, error, duration):
        statuses.append((attempt, status))

    with RecursivePool(max_workers=2) as pool:
        node = RecursiveFuture(flaky, retries=retries, retry_delay=retry_delay, on_attempt=record)
        result = pool.result(node, timeout=5)
    return result, statuses


def timeout_retry(timeout=0.05, retries=1):
    """Timeout is per attempt: the first attempt times out, the second succeeds."""
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    attempts = []
    statuses = []

    def slow_first():
        attempts.append(1)
        if len(attempts) == 1:
            started.set()
            release.wait(5)
            finished.set()
            return "late"
        return "ok"

    def record(attempt, status, error, duration):
        statuses.append((attempt, status, type(error).__name__ if error else None))

    with RecursivePool(max_workers=1) as pool:
        node = RecursiveFuture(slow_first, timeout=timeout, retries=retries, on_attempt=record)
        evaluation = pool.submit(node)
        started.wait(5)
        try:
            result = evaluation.result(timeout=5)
        finally:
            release.set()
            finished.wait(5)
    return result, statuses


def guard_rejects_wait():
    """Show ``guard`` rejecting one wait, then allowing the completed result."""
    gate = threading.Event()
    reject = threading.Event()
    reject.set()

    def guarded():
        gate.wait(5)
        return "released"

    def guard(node):
        if reject.is_set():
            raise RuntimeError("guard refused wait")

    with RecursivePool(max_workers=1) as pool:
        node = RecursiveFuture(guarded, guard=guard).set_name("guarded")
        evaluation = pool.submit(node)
        try:
            node.result(timeout=1)
            rejected = None
        except RuntimeError as exc:
            rejected = str(exc)
        finally:
            reject.clear()
            gate.set()
        result = evaluation.result(timeout=5)
    return rejected, result


def cancel_pending_node():
    """Cancel a pending node before dispatch so its body never runs."""
    blocker_started = threading.Event()
    blocker_release = threading.Event()
    pending_ran = []

    def blocker():
        blocker_started.set()
        blocker_release.wait(5)
        return "blocked"

    with RecursivePool(max_workers=1) as pool:
        running = RecursiveFuture(blocker).set_name("blocker")
        running_evaluation = pool.submit(running)
        blocker_started.wait(5)
        pending = RecursiveFuture(lambda: pending_ran.append(1) or "ran").set_name("pending")
        pool.submit(pending)
        cancel_return = pending.cancel()
        cancelled = pending.cancelled()
        blocker_release.set()
        blocker_result = running_evaluation.result(timeout=5)
    return {
        "pending_cancel": cancel_return,
        "pending_cancelled": cancelled,
        "blocker": blocker_result,
        "pending_ran": bool(pending_ran),
    }


def cancel_running_node(retries=3):
    """Cancel a running node: cancel status, no retries, dependent cascade."""
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    statuses = []
    runs = []

    def long_body():
        runs.append(1)
        started.set()
        release.wait(5)
        finished.set()
        return "late-result"

    def record(attempt, status, error, duration):
        statuses.append((attempt, status))

    with RecursivePool(max_workers=2) as pool:
        node = RecursiveFuture(long_body, retries=retries, on_attempt=record).set_name("long")
        dependent = RecursiveFuture(lambda value: value, node).set_name("dependent")
        pool.submit(dependent)
        started.wait(5)
        cancel_return = node.cancel()
        node_cancelled = node.cancelled()
        dependent_cancelled = dependent.cancelled()
        try:
            node.result(timeout=1)
            result = None
        except CancelledError as exc:
            result = type(exc).__name__
        finally:
            release.set()
            finished.wait(5)
    return {
        "running_cancel": cancel_return,
        "node_cancelled": node_cancelled,
        "dependent_cancelled": dependent_cancelled,
        "running_result": result,
        "cancel_statuses": statuses,
        "runs": len(runs),
    }


def process_retry(counter_path, succeed_on=2, retries=1, retry_delay=0.01):
    """Carry the same retry policy into a process-mode node body."""
    statuses = []
    with RecursivePool(max_workers=1) as pool:
        node = RecursiveFuture(
            _process_flaky,
            str(counter_path),
            succeed_on,
            process=True,
            retries=retries,
            retry_delay=retry_delay,
            on_attempt=lambda attempt, status, error, duration: statuses.append((attempt, status)),
        )
        result = pool.result(node, timeout=30)
    return result, statuses
