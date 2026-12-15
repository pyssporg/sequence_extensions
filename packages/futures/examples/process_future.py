"""Direct ProcessFuture: result, timeout, retries, cancel, and kill.

Runs a callable across a process boundary, shows a policy timeout killing a
sleeping child, retries with on_attempt statuses and an attempt count, and
stops a running child with cancel() and kill().

Run::

    python packages/futures/examples/process_future.py
"""

from __future__ import annotations

import multiprocessing
import tempfile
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


def main(argv=None):
    outcomes = {}

    # A return value crosses the process boundary.
    outcomes["doubled"] = ProcessFuture(double, 21).result(timeout=30)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # A policy timeout kills the child before the sleeping body writes.
        timeout_marker = tmp_path / "timeout-finished"
        timeout_statuses = []
        timed = ProcessFuture(
            sleep_then_mark,
            5.0,
            str(timeout_marker),
            timeout=0.5,
            on_attempt=lambda attempt, status, error, duration: timeout_statuses.append(
                (attempt, status, type(error).__name__ if error else None)
            ),
        )
        try:
            timed.result(timeout=30)
        except TimeoutError as exc:
            outcomes["timeout"] = str(exc)
        outcomes["timeout_attempts"] = timed.attempts
        outcomes["timeout_marker"] = timeout_marker.exists()
        outcomes["timeout_statuses"] = timeout_statuses

        # Retries run one fresh child per attempt; attempts counts started ones.
        counter = tmp_path / "attempts"
        retry_statuses = []
        retried = ProcessFuture(
            flaky,
            str(counter),
            3,
            retries=2,
            retry_delay=0.01,
            on_attempt=lambda attempt, status, error, duration: retry_statuses.append(
                (attempt, status)
            ),
        )
        outcomes["retried"] = retried.result(timeout=30)
        outcomes["retry_attempts"] = retried.attempts
        outcomes["retry_statuses"] = retry_statuses

        # cancel() and kill() stop the child and end the future cancelled.
        cancel_marker = tmp_path / "cancel-finished"
        cancelled = ProcessFuture(sleep_then_mark, 5.0, str(cancel_marker))
        outcomes["cancel_return"] = cancelled.cancel()
        try:
            cancelled.result(timeout=30)
        except CancelledError:
            outcomes["cancel_result"] = "CancelledError"
        outcomes["cancel_marker"] = cancel_marker.exists()

        kill_marker = tmp_path / "kill-finished"
        killed = ProcessFuture(sleep_then_mark, 5.0, str(kill_marker))
        killed.kill()
        try:
            killed.result(timeout=30)
        except CancelledError:
            outcomes["kill_result"] = "CancelledError"
        outcomes["kill_marker"] = kill_marker.exists()
        outcomes["kill_cancelled"] = killed.cancelled()

    outcomes["children_left"] = len(multiprocessing.active_children())

    print("doubled:         ", outcomes["doubled"])
    print("timeout:         ", outcomes["timeout"])
    print("timeout attempts:", outcomes["timeout_attempts"])
    print("timeout marker:  ", outcomes["timeout_marker"])
    print("timeout statuses:", outcomes["timeout_statuses"])
    print("retried:         ", outcomes["retried"], "attempts:", outcomes["retry_attempts"])
    print("retry statuses:  ", outcomes["retry_statuses"])
    print(
        "cancel:          ",
        outcomes["cancel_return"],
        outcomes["cancel_result"],
        "marker:",
        outcomes["cancel_marker"],
    )
    print(
        "kill:            ",
        outcomes["kill_result"],
        "marker:",
        outcomes["kill_marker"],
        "cancelled:",
        outcomes["kill_cancelled"],
    )
    print("children left:   ", outcomes["children_left"])
    return outcomes


if __name__ == "__main__":
    main()
