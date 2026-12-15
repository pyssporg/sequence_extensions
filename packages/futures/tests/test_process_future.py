"""ProcessFuture: the process-backed future and its three guards.

Workers are module-level functions so the ``spawn`` context can pickle them
by name, as the flow process tests do.
"""

import concurrent.futures
import multiprocessing
import os
import pickle
import threading
import time
from concurrent.futures import CancelledError
from pathlib import Path

import pytest

from sequence_extensions.futures.process_future import ProcessFuture


# ---------------------------------------------------------------- #
# Module-level workers (picklable by contract)
# ---------------------------------------------------------------- #
def _double(x):
    return x * 2


def _add(a, b=0):
    return a + b


def _boom(value):
    raise ValueError(f"bad {value}")


def _sleep_then_touch(seconds, marker):
    time.sleep(seconds)
    Path(marker).write_text("done")
    return "finished"


class UnpicklableError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.lock = threading.Lock()  # makes the exception unpicklable


def _raise_unpicklable():
    raise UnpicklableError("cannot ship me")


def _return_unpicklable():
    return threading.Lock()


def _abort(code):
    os._exit(code)


def _raise_system_exit():
    raise SystemExit(3)


def _count(path):
    """Increment a file counter and return the new value (spawn-safe)."""
    marker = Path(path)
    try:
        attempt = int(marker.read_text())
    except FileNotFoundError:
        attempt = 0
    attempt += 1
    marker.write_text(str(attempt))
    return attempt


def _flaky(path, succeed_on):
    attempt = _count(path)
    if attempt < succeed_on:
        raise RuntimeError(f"attempt {attempt}")
    return attempt


def _slow_first(path, seconds):
    attempt = _count(path)
    if attempt == 1:
        time.sleep(seconds)
    return attempt


# ---------------------------------------------------------------- #
# Results and failures
# ---------------------------------------------------------------- #
def test_result_crosses_the_process_boundary():
    assert ProcessFuture(_double, 21).result(timeout=30) == 42


def test_keyword_arguments_reach_the_callable():
    assert ProcessFuture(_add, 1, b=2).result(timeout=30) == 3


def test_exception_type_and_message_survive():
    with pytest.raises(ValueError, match="bad 7"):
        ProcessFuture(_boom, 7).result(timeout=30)


def test_unpicklable_result_is_reported():
    with pytest.raises(pickle.PicklingError, match="cannot cross a process boundary"):
        ProcessFuture(_return_unpicklable).result(timeout=30)


def test_unpicklable_exception_is_reported():
    with pytest.raises(pickle.PicklingError, match="UnpicklableError"):
        ProcessFuture(_raise_unpicklable).result(timeout=30)


def test_child_death_without_message_is_an_error():
    with pytest.raises(ChildProcessError, match="before sending a result"):
        ProcessFuture(_abort, 7).result(timeout=30)


def test_base_exception_is_normalised_into_an_ordinary_one():
    with pytest.raises(RuntimeError, match="SystemExit"):
        ProcessFuture(_raise_system_exit).result(timeout=30)


# ---------------------------------------------------------------- #
# Timeout
# ---------------------------------------------------------------- #
def test_timeout_kills_the_child(tmp_path):
    marker = tmp_path / "finished"
    future = ProcessFuture(_sleep_then_touch, 5.0, str(marker), timeout=0.2)
    with pytest.raises(TimeoutError, match="attempt 1 exceeded"):
        future.result(timeout=30)
    assert future.attempts == 1
    assert not marker.exists()  # the child never reached its write
    assert multiprocessing.active_children() == []  # and it is gone, not orphaned


def test_timeout_is_per_attempt(tmp_path):
    counter = tmp_path / "slow"
    future = ProcessFuture(_slow_first, str(counter), 5.0, timeout=0.3, retries=1)
    assert future.result(timeout=30) == 2
    assert future.attempts == 2


# ---------------------------------------------------------------- #
# Retries
# ---------------------------------------------------------------- #
def test_retries_end_in_success(tmp_path):
    counter = tmp_path / "attempts"
    future = ProcessFuture(_flaky, str(counter), 3, retries=2)
    assert future.result(timeout=30) == 3
    assert future.attempts == 3


def test_exhausted_retries_raise_the_last_failure():
    future = ProcessFuture(_boom, "x", retries=2)
    with pytest.raises(ValueError, match="bad x"):
        future.result(timeout=30)
    assert future.attempts == 3


def test_unpicklable_callable_is_terminal_not_retried():
    future = ProcessFuture(lambda x: x, retries=3)
    with pytest.raises((TypeError, AttributeError, pickle.PicklingError)):
        future.result(timeout=30)
    assert future.attempts == 1


# ---------------------------------------------------------------- #
# Cancel and kill
# ---------------------------------------------------------------- #
@pytest.mark.parametrize("action", ["cancel", "kill"])
def test_cancel_or_kill_stops_the_child(action, tmp_path):
    marker = tmp_path / "finished"
    future = ProcessFuture(_sleep_then_touch, 5.0, str(marker))
    if action == "cancel":
        assert future.cancel() is True
    else:
        future.kill()
    with pytest.raises(CancelledError):
        future.result(timeout=30)
    assert future.cancelled()
    assert not marker.exists()
    assert multiprocessing.active_children() == []


def test_cancel_after_done_returns_false():
    future = ProcessFuture(_double, 1)
    assert future.result(timeout=30) == 2
    assert future.cancel() is False


# ---------------------------------------------------------------- #
# Standard future protocol
# ---------------------------------------------------------------- #
def test_it_interops_with_the_stdlib_future_protocol():
    futures = [ProcessFuture(_double, n) for n in (1, 2)]
    done, not_done = concurrent.futures.wait(futures, timeout=30)
    assert not_done == set()
    assert len(done) == 2
    results = sorted(
        f.result() for f in concurrent.futures.as_completed(futures, timeout=30)
    )
    assert results == [2, 4]

    seen = []
    future = ProcessFuture(_double, 3)
    assert future.result(timeout=30) == 6
    future.add_done_callback(seen.append)  # done: stdlib invokes it immediately
    assert seen == [future]


# ---------------------------------------------------------------- #
# Validation
# ---------------------------------------------------------------- #
@pytest.mark.parametrize(
    "kwargs",
    [
        {"timeout": 0},
        {"timeout": -1},
        {"timeout": float("inf")},
        {"timeout": float("nan")},
        {"retries": -1},
        {"retries": 1.5},
        {"retries": True},
        {"retry_delay": -0.1},
        {"retry_delay": float("inf")},
    ],
)
def test_invalid_policy_is_rejected(kwargs):
    with pytest.raises(ValueError):
        ProcessFuture(_double, 1, **kwargs)


def test_non_callable_is_rejected():
    with pytest.raises(TypeError):
        ProcessFuture(42)
