"""GraphFuture attempt options and cancellation, plus direct ProcessFuture reporting."""

import concurrent.futures
import multiprocessing
import threading
import time
from concurrent.futures import CancelledError
from pathlib import Path

import pytest

from sequence_extensions.futures import GraphFuture, GraphPool, ProcessFuture


# ---------------------------------------------------------------- #
# Module-level workers (picklable by contract for spawn children)
# ---------------------------------------------------------------- #
def _count(path):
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


def _sleep_then_mark(seconds, marker):
    time.sleep(seconds)
    Path(marker).write_text("done")
    return "finished"


def _marker_sleep(start_marker, seconds, end_marker):
    Path(start_marker).write_text("started")
    time.sleep(seconds)
    Path(end_marker).write_text("done")
    return "done"


def _boom(message):
    raise ValueError(message)


def _add(a, b=0):
    return a + b


def _returns_future():
    return concurrent.futures.Future()


def _wait_for_path(path, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if Path(path).exists():
            return True
        time.sleep(0.01)
    return False


# ---------------------------------------------------------------- #
# Thread mode: retries, timeout, reporting
# ---------------------------------------------------------------- #
def test_thread_retries_end_in_success():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError(f"attempt {len(calls)}")
        return len(calls)

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(flaky, retries=2, retry_delay=0.01)
        assert pool.result(node, wait_timeout=5) == 3
    assert len(calls) == 3


def test_thread_timeout_is_per_attempt_and_retries():
    calls = []

    def slow_first():
        calls.append(1)
        if len(calls) == 1:
            time.sleep(0.3)
        return len(calls)

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(slow_first, timeout=0.05, retries=1)
        assert pool.result(node, wait_timeout=5) == 2
    assert len(calls) == 2


def test_thread_timeout_exhausted_raises_timeout_error():
    def slow():
        time.sleep(0.3)
        return "late"

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(slow, timeout=0.05)
        with pytest.raises(TimeoutError, match="exceeded"):
            pool.result(node, wait_timeout=5)


def test_thread_on_attempt_reports_each_attempt_and_status():
    events = []
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ValueError(f"attempt {len(calls)}")
        return 42

    def report(attempt, status, error, duration):
        events.append((attempt, status, error, duration))

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(flaky, retries=2, on_attempt=report)
        assert pool.result(node, wait_timeout=5) == 42

    assert [(a, s) for a, s, _, _ in events] == [
        (1, "error"),
        (2, "error"),
        (3, "ok"),
    ]
    assert [type(e) for a, s, e, _ in events[:2]] == [ValueError, ValueError]
    assert events[-1][2] is None
    assert all(d >= 0 for _, _, _, d in events)


def test_thread_on_attempt_callback_exception_is_swallowed():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("first")
        return "ok"

    def broken_callback(attempt, status, error, duration):
        raise KeyError("callback failed")

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(flaky, retries=1, on_attempt=broken_callback)
        assert pool.result(node, wait_timeout=5) == "ok"
    assert len(calls) == 2


# ---------------------------------------------------------------- #
# Process mode: retries, timeout, returned future
# ---------------------------------------------------------------- #
def test_process_retries_end_in_success(tmp_path):
    counter = tmp_path / "attempts"
    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(_flaky, str(counter), 3, process=True, retries=2)
        assert pool.result(node, wait_timeout=30) == 3


def test_process_timeout_kills_child_and_retries_per_attempt(tmp_path):
    counter = tmp_path / "attempts"
    events = []
    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(
            _slow_first,
            str(counter),
            2.0,
            process=True,
            timeout=0.2,
            retries=1,
            on_attempt=lambda a, s, e, d: events.append((a, s, e, d)),
        )
        assert pool.result(node, wait_timeout=30) == 2
    assert [(a, s) for a, s, _, _ in events] == [(1, "timeout"), (2, "ok")]
    assert isinstance(events[0][2], TimeoutError)
    assert multiprocessing.active_children() == []


def test_process_timeout_exhausted_raises_timeout_error(tmp_path):
    marker = tmp_path / "finished"
    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(
            _sleep_then_mark, 5.0, str(marker), process=True, timeout=0.2
        )
        with pytest.raises(TimeoutError, match="exceeded"):
            pool.result(node, wait_timeout=30)
    assert not marker.exists()
    assert multiprocessing.active_children() == []


def test_process_returned_future_is_a_clear_type_error():
    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(_returns_future, process=True)
        with pytest.raises(TypeError, match="not a future"):
            pool.result(node, wait_timeout=30)


# ---------------------------------------------------------------- #
# ProcessFuture direct on_attempt
# ---------------------------------------------------------------- #
def test_process_future_on_attempt_statuses_and_callback_exception(tmp_path):
    counter = tmp_path / "attempts"
    events = []
    future = ProcessFuture(
        _slow_first,
        str(counter),
        2.0,
        timeout=0.2,
        retries=1,
        on_attempt=lambda a, s, e, d: events.append((a, s, e, d)),
    )
    assert future.result(timeout=30) == 2
    assert [(a, s) for a, s, _, _ in events] == [(1, "timeout"), (2, "ok")]
    assert isinstance(events[0][2], TimeoutError)

    def broken_callback(attempt, status, error, duration):
        raise RuntimeError("callback failed")

    counter2 = tmp_path / "attempts2"
    retry_future = ProcessFuture(
        _flaky, str(counter2), 2, retries=1, on_attempt=broken_callback
    )
    assert retry_future.result(timeout=30) == 2


# ---------------------------------------------------------------- #
# Cancellation
# ---------------------------------------------------------------- #
def test_cancel_pending_node_never_runs():
    started = threading.Event()
    release = threading.Event()
    called = []

    def blocker():
        started.set()
        release.wait(5)
        return "blocked"

    with GraphPool(max_workers=1) as pool:
        blocker_node = GraphFuture(blocker)
        pool.bind(blocker_node)
        assert started.wait(5)
        pending = GraphFuture(lambda: called.append(1) or "ran")
        pool.bind(pending)
        assert pending.cancel() is True
        assert pending.cancelled() is True
        assert pending.cancel() is False
        release.set()
        assert pool.result(blocker_node, wait_timeout=5) == "blocked"
        assert pending.cancelled() is True
        assert pending.done() is True
    assert called == []


def test_cancel_running_thread_discards_late_result_and_cancels_dependent():
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    calls = []
    events = []

    def slow():
        calls.append(1)
        started.set()
        release.wait(5)
        finished.set()
        return "late-result"

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(
            slow,
            retries=3,
            on_attempt=lambda a, s, e, d: events.append((a, s, e, d)),
        )
        dependent = GraphFuture(lambda value: value, node)
        pool.bind(dependent)
        assert started.wait(5)
        assert node.cancel() is True
        assert node.cancelled() is True
        assert node.cancel() is False
        with pytest.raises(CancelledError):
            node.result(wait_timeout=2)
        with pytest.raises(CancelledError):
            dependent.result(wait_timeout=2)
        assert dependent.cancelled() is True
        assert [(a, s) for a, s, _, _ in events] == [(1, "cancelled")]
        release.set()
        assert finished.wait(5)
        assert node.cancelled() is True
        assert not node.has_result()
    assert calls == [1]


def test_cancel_running_process_kills_child_and_cancels_dependent(tmp_path):
    start_marker = tmp_path / "started"
    end_marker = tmp_path / "finished"
    events = []

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(
            _marker_sleep,
            str(start_marker),
            5.0,
            str(end_marker),
            process=True,
            on_attempt=lambda a, s, e, d: events.append((a, s, e, d)),
        )
        dependent = GraphFuture(lambda value: value, node)
        pool.bind(dependent)
        assert _wait_for_path(start_marker)
        assert node.cancel() is True
        assert node.cancelled() is True
        with pytest.raises(CancelledError):
            node.result(wait_timeout=5)
        with pytest.raises(CancelledError):
            dependent.result(wait_timeout=5)
        assert dependent.cancelled() is True
        assert not end_marker.exists()
        assert multiprocessing.active_children() == []
        assert [(a, s) for a, s, _, _ in events] == [(1, "cancelled")]


def test_cancel_after_done_returns_false():
    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(_add, 2, 3)
        assert pool.result(node, wait_timeout=5) == 5
        assert node.cancel() is False
        assert node.result() == 5


def test_retry_delay_wait_wakes_on_cancel_thread_mode():
    first_error = threading.Event()

    def always_fails():
        raise RuntimeError("boom")

    def report(attempt, status, error, duration):
        if status == "error":
            first_error.set()

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(always_fails, retries=5, retry_delay=5.0, on_attempt=report)
        pool.bind(node)
        assert first_error.wait(5)
        time.sleep(0.05)
        started = time.monotonic()
        assert node.cancel() is True
        assert time.monotonic() - started < 1.0
        assert node.cancelled() is True


def test_retry_delay_wait_wakes_on_cancel_process_mode():
    first_error = threading.Event()

    def report(attempt, status, error, duration):
        if status == "error":
            first_error.set()

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(
            _boom,
            "x",
            process=True,
            retries=5,
            retry_delay=5.0,
            on_attempt=report,
        )
        pool.bind(node)
        assert first_error.wait(30)
        time.sleep(0.05)
        started = time.monotonic()
        assert node.cancel() is True
        assert time.monotonic() - started < 1.0
        assert node.cancelled() is True
        assert multiprocessing.active_children() == []


# ---------------------------------------------------------------- #
# Validation and default compatibility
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
def test_graph_future_invalid_attempt_policy_is_rejected(kwargs):
    with pytest.raises(ValueError):
        GraphFuture(_add, 1, 2, **kwargs)


def test_graph_future_non_callable_on_attempt_is_rejected():
    with pytest.raises(TypeError):
        GraphFuture(_add, 1, 2, on_attempt=42)
    with pytest.raises(TypeError):
        ProcessFuture(_add, 1, 2, on_attempt=42)


def test_graph_future_defaults_behave_as_before():
    with GraphPool(max_workers=2) as pool:
        a = GraphFuture(_add, 2, 3)
        b = GraphFuture(_add, a, 4)
        assert pool.result(b, wait_timeout=5) == 9
        with pytest.raises(ValueError, match="boom"):
            pool.result(GraphFuture(_boom, "boom"), wait_timeout=5)
