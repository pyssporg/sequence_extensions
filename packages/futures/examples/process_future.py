"""Direct ProcessFuture examples: one small function per behaviour.

Each function takes any marker path explicitly and returns a plain value or
dict.  The command-line runner is ``cli.py``.
"""

from __future__ import annotations

import multiprocessing
import time
from concurrent.futures import CancelledError
from pathlib import Path

from sequence_extensions import ProcessFuture


def double(value):
    return value * 2


def sleep_then_mark(seconds, marker):
    time.sleep(seconds)
    Path(marker).write_text("finished")
    return "finished"


def bump(path):
    marker = Path(path)
    try:
        attempt = int(marker.read_text())
    except FileNotFoundError:
        attempt = 0
    attempt += 1
    marker.write_text(str(attempt))
    return attempt


def flaky(path, succeed_on):
    attempt = bump(path)
    if attempt < succeed_on:
        raise RuntimeError(f"attempt {attempt} failed")
    return attempt


def process_result(value=21):
    """Run one callable across a process boundary and return its value."""
    return ProcessFuture(double, value).result(timeout=30)


def process_timeout(marker_path, sleep_seconds=5.0, timeout=0.5):
    """Kill a sleeping child on a per-attempt timeout before it writes the marker."""
    statuses = []
    future = ProcessFuture(
        sleep_then_mark,
        sleep_seconds,
        str(marker_path),
        timeout=timeout,
        on_attempt=lambda attempt, status, error, duration: statuses.append(
            (attempt, status, type(error).__name__ if error else None)
        ),
    )
    try:
        future.result(timeout=30)
        error = None
    except TimeoutError as exc:
        error = str(exc)
    return {
        "timeout": error,
        "timeout_attempts": future.attempts,
        "timeout_marker": Path(marker_path).exists(),
        "timeout_statuses": statuses,
    }


def process_retry(counter_path, succeed_on=3, retries=2, retry_delay=0.01):
    """Retry with one fresh child per attempt and report ``on_attempt`` statuses."""
    statuses = []
    future = ProcessFuture(
        flaky,
        str(counter_path),
        succeed_on,
        retries=retries,
        retry_delay=retry_delay,
        on_attempt=lambda attempt, status, error, duration: statuses.append((attempt, status)),
    )
    result = future.result(timeout=30)
    return {
        "retried": result,
        "retry_attempts": future.attempts,
        "retry_statuses": statuses,
    }


def process_cancel(marker_path, sleep_seconds=5.0):
    """Cancel a sleeping child and report the cancelled future and marker state."""
    future = ProcessFuture(sleep_then_mark, sleep_seconds, str(marker_path))
    cancel_return = future.cancel()
    try:
        future.result(timeout=30)
        result = None
    except CancelledError as exc:
        result = type(exc).__name__
    return {
        "cancel_return": cancel_return,
        "cancel_result": result,
        "cancel_marker": Path(marker_path).exists(),
    }


def process_kill(marker_path, sleep_seconds=5.0):
    """Kill a sleeping child and report the cancelled future and marker state."""
    future = ProcessFuture(sleep_then_mark, sleep_seconds, str(marker_path))
    future.kill()
    try:
        future.result(timeout=30)
        result = None
    except CancelledError as exc:
        result = type(exc).__name__
    return {
        "kill_result": result,
        "kill_marker": Path(marker_path).exists(),
        "kill_cancelled": future.cancelled(),
    }


def active_children_count():
    """Return the number of active child processes still alive."""
    return len(multiprocessing.active_children())
