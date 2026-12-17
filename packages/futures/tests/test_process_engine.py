"""ProcessAttempt: the internal child-process engine and its guards.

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

from sequence_extensions.futures._internal.process import ProcessAttempt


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
    assert ProcessAttempt(_double, 21).result(timeout=30) == 42


def test_keyword_arguments_reach_the_callable():
    assert ProcessAttempt(_add, 1, b=2).result(timeout=30) == 3


def test_exception_type_and_message_survive():
    with pytest.raises(ValueError, match="bad 7"):
        ProcessAttempt(_boom, 7).result(timeout=30)


def test_unpicklable_result_is_reported():
    with pytest.raises(pickle.PicklingError, match="cannot cross a process boundary"):
        ProcessAttempt(_return_unpicklable).result(timeout=30)


def test_unpicklable_exception_is_reported():
    with pytest.raises(pickle.PicklingError, match="UnpicklableError"):
        ProcessAttempt(_raise_unpicklable).result(timeout=30)


def test_child_death_without_message_is_an_error():
    with pytest.raises(ChildProcessError, match="before sending a result"):
        ProcessAttempt(_abort, 7).result(timeout=30)


def test_base_exception_is_normalised_into_an_ordinary_one():
    with pytest.raises(RuntimeError, match="SystemExit"):
        ProcessAttempt(_raise_system_exit).result(timeout=30)


# ---------------------------------------------------------------- #
# Timeout
# ---------------------------------------------------------------- #
def test_timeout_kills_the_child(tmp_path):  # CP-090
    marker = tmp_path / "finished"
    future = ProcessAttempt(_sleep_then_touch, 5.0, str(marker), timeout=0.2)
    with pytest.raises(TimeoutError, match="attempt 1 exceeded"):
        future.result(timeout=30)
    assert future.attempts == 1
    assert not marker.exists()  # the child never reached its write
    assert multiprocessing.active_children() == []  # and it is gone, not orphaned


def test_timeout_is_per_attempt(tmp_path):  # CP-090
    counter = tmp_path / "slow"
    future = ProcessAttempt(_slow_first, str(counter), 5.0, timeout=0.3, retries=1)
    assert future.result(timeout=30) == 2
    assert future.attempts == 2


# ---------------------------------------------------------------- #
# Retries
# ---------------------------------------------------------------- #
def test_retries_end_in_success(tmp_path):  # CP-090
    counter = tmp_path / "attempts"
    future = ProcessAttempt(_flaky, str(counter), 3, retries=2)
    assert future.result(timeout=30) == 3
    assert future.attempts == 3


def test_exhausted_retries_raise_the_last_failure():  # CP-090
    future = ProcessAttempt(_boom, "x", retries=2)
    with pytest.raises(ValueError, match="bad x"):
        future.result(timeout=30)
    assert future.attempts == 3


def test_unpicklable_callable_is_terminal_not_retried():
    future = ProcessAttempt(lambda x: x, retries=3)
    with pytest.raises((TypeError, AttributeError, pickle.PicklingError)):
        future.result(timeout=30)
    assert future.attempts == 1


# ---------------------------------------------------------------- #
# Cancel and kill
# ---------------------------------------------------------------- #
@pytest.mark.parametrize("action", ["cancel", "kill"])
def test_cancel_or_kill_stops_the_child(action, tmp_path):
    marker = tmp_path / "finished"
    future = ProcessAttempt(_sleep_then_touch, 5.0, str(marker))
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
    future = ProcessAttempt(_double, 1)
    assert future.result(timeout=30) == 2
    assert future.cancel() is False


# ---------------------------------------------------------------- #
# Standard future protocol
# ---------------------------------------------------------------- #
def test_it_interops_with_the_stdlib_future_protocol():
    futures = [ProcessAttempt(_double, n) for n in (1, 2)]
    done, not_done = concurrent.futures.wait(futures, timeout=30)
    assert not_done == set()
    assert len(done) == 2
    results = sorted(f.result() for f in concurrent.futures.as_completed(futures, timeout=30))
    assert results == [2, 4]

    seen = []
    future = ProcessAttempt(_double, 3)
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
        ProcessAttempt(_double, 1, **kwargs)


def test_non_callable_is_rejected():
    with pytest.raises(TypeError):
        ProcessAttempt(42)


# ---------------------------------------------------------------- #
# Transport helpers and supervisor settling edges
# ---------------------------------------------------------------- #
def _deferred(monkeypatch, *args, **kwargs):
    """Build a ProcessAttempt whose supervisor thread waits for an explicit call."""
    from sequence_extensions.futures._internal import process as pf

    targets = []

    class DeferredThread:
        def __init__(self, target, name=None, daemon=None):
            targets.append(target)

        def start(self):
            return None

    monkeypatch.setattr(pf.threading, "Thread", DeferredThread)
    future = pf.ProcessAttempt(*args, **kwargs)
    return future, targets[-1]


def test_send_swallows_a_closed_pipe():
    from sequence_extensions.futures._internal.child import ChildProcess

    class Closed:
        def send(self, message):
            raise BrokenPipeError("parent gone")

    assert ChildProcess.send(Closed(), ("ok", 1)) is None


def test_terminate_tolerates_lookup_errors_and_kills_live_child():
    from sequence_extensions.futures._internal.child import TERMINATE_GRACE, ChildProcess

    class Stubborn:
        def __init__(self):
            self.joined = []

        def terminate(self):
            raise ProcessLookupError

        def join(self, timeout=None):
            self.joined.append(timeout)

        def is_alive(self):
            return True

        def kill(self):
            raise OSError("already gone")

    proc = Stubborn()
    ChildProcess.terminate(proc)
    assert proc.joined == [TERMINATE_GRACE, None]


def test_cancel_before_supervisor_starts_ends_cancelled(monkeypatch):
    future, target = _deferred(monkeypatch, _double, 2)
    assert future.cancel() is True
    target()
    assert future.cancelled()
    assert future.attempts == 0
    with pytest.raises(CancelledError):
        future.result(timeout=1)


def test_kill_before_first_attempt_finishes_cancelled(monkeypatch):
    future, target = _deferred(monkeypatch, _double, 2)
    future.kill()
    target()
    assert future.cancelled()
    assert future.attempts == 0
    with pytest.raises(CancelledError):
        future.result(timeout=1)


def test_cancel_racing_a_successful_attempt_wins(monkeypatch):
    future, target = _deferred(monkeypatch, _double, 2)

    def run():
        future._cancel_event.set()
        return ("ok", 4)

    future.run_attempt = run
    target()
    assert future.cancelled()
    with pytest.raises(CancelledError):
        future.result(timeout=1)


def test_cancelled_attempt_status_is_reported(monkeypatch):
    events = []
    future, target = _deferred(
        monkeypatch,
        _double,
        2,
        on_attempt=lambda attempt, status, error, duration: events.append((attempt, status, error)),
    )
    future.run_attempt = lambda: ("cancelled", None)
    target()
    assert future.cancelled()
    assert events == [(1, "cancelled", None)]
    with pytest.raises(CancelledError):
        future.result(timeout=1)


def test_supervisor_bug_settles_the_future_instead_of_hanging(monkeypatch):
    future, target = _deferred(monkeypatch, _double, 2)

    def broken():
        raise RuntimeError("supervisor bug")

    future.run_attempt = broken
    target()
    assert future.done()
    with pytest.raises(RuntimeError, match="supervisor bug"):
        future.result(timeout=1)


def test_external_cancellation_during_callback_leaves_result_unset(monkeypatch):
    future, target = _deferred(monkeypatch, _double, 2)
    future._on_attempt = lambda attempt, status, error, duration: future.finish_cancelled()
    future.run_attempt = lambda: ("ok", 4)
    target()
    assert future.cancelled()
    with pytest.raises(CancelledError):
        future.result(timeout=1)


def test_external_cancellation_during_callback_leaves_error_unset(monkeypatch):
    future, target = _deferred(monkeypatch, _double, 2)
    future._on_attempt = lambda attempt, status, error, duration: future.finish_cancelled()
    future.run_attempt = lambda: ("error", ValueError("boom"))
    target()
    assert future.cancelled()
    with pytest.raises(CancelledError):
        future.result(timeout=1)
