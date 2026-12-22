"""Uniform cancellation regressions for direct steps and exact evaluations."""

import concurrent.futures
import os
import threading
import time
from pathlib import Path

import pytest

from sequence_extensions.futures import (
    BusyStepError,
    RecursiveFuture,
    RecursivePool,
)
from sequence_extensions.futures._internal.child import SPAWN
from sequence_extensions.futures._internal.engine import Execution


def _run_direct(node, results):
    try:
        results.append(node.run())
    except BaseException as exc:
        results.append(exc)


def _process_sleep_then_mark(seconds, marker):
    Path(marker).write_text(str(os.getpid()))
    time.sleep(seconds)
    Path(marker).write_text("finished")


def _process_sleep(seconds):
    time.sleep(seconds)


class _CancelDuringReduce:
    def __init__(self, reducing, cancel_returned):
        self.node = None
        self.reducing = reducing
        self.cancel_returned = cancel_returned

    def __call__(self):
        return "body ran"

    def __reduce__(self):
        self.reducing.set()
        self.node.cancel()
        self.cancel_returned.set()
        return _process_sleep, (0,)


def _process_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def _wait_for_file(path, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return True
        time.sleep(0.01)
    return False


def test_prestart_cancel_wins_admission_without_lifecycle_and_is_not_sticky(monkeypatch):
    entered = threading.Event()
    release = threading.Event()
    events = []
    reports = []
    results = []
    original_fire_start = Execution.fire_start

    def gated_fire_start(execution):
        entered.set()
        release.wait(5)
        return original_fire_start(execution)

    monkeypatch.setattr(Execution, "fire_start", gated_fire_start)
    node = RecursiveFuture(
        lambda: events.append("body") or "fresh",
        retries=2,
        on_start=lambda _node: events.append("start"),
        on_end=lambda _node: events.append("end"),
        on_attempt=lambda *report: reports.append(report),
    )
    worker = threading.Thread(target=_run_direct, args=(node, results))
    worker.start()
    try:
        assert entered.wait(2)
        assert node.cancel() is True
    finally:
        release.set()
        worker.join(5)

    assert not worker.is_alive()
    assert isinstance(results[0], concurrent.futures.CancelledError)
    assert events == []
    assert reports == []

    node.clear_state()
    assert node.run() == "fresh"
    assert events == ["start", "body", "end"]
    assert [report[1] for report in reports] == ["ok"]


def test_evaluation_cancel_covers_active_pending_and_returned_claims():
    gate = threading.Event()
    started = threading.Event()
    calls = []
    events = []
    root_calls = []
    settled = RecursiveFuture(lambda: "settled").set_name("settled")
    assert settled.run() == "settled"

    def active_body():
        calls.append(1)
        if len(calls) == 1:
            started.set()
            gate.wait(5)
            return "late"
        return "fresh"

    active = RecursiveFuture(
        active_body,
        on_start=lambda _node: events.append("start"),
        on_end=lambda _node: events.append("end"),
    ).set_name("active")
    queued = RecursiveFuture(lambda: "queued").set_name("queued")
    root = RecursiveFuture(
        lambda *values: root_calls.append(values), settled, active, queued
    ).set_name("root")

    with RecursivePool(1) as pool:
        forced = None
        try:
            evaluation = pool.submit(root)
            assert started.wait(2)
            assert evaluation.cancel() is True
            with pytest.raises(concurrent.futures.CancelledError):
                evaluation.result(timeout=1)
            assert active.cancelled() and queued.cancelled()
            assert settled.result() == "settled"
            assert events == ["start", "end"]
            assert root_calls == []

            active.clear_state()
            with pytest.raises(BusyStepError):
                pool.submit(active).result(timeout=1)
            forced = pool.submit(active, force=True)
            gate.set()
            assert forced.result(timeout=2) == "fresh"
        finally:
            gate.set()
            if forced is not None:
                forced.result(timeout=2)
    assert calls == [1, 1]


def test_evaluation_cancel_covers_returned_active_work_and_preserves_raw_success():
    gate = threading.Event()
    started = threading.Event()
    inner = RecursiveFuture(
        lambda: started.set() or gate.wait(5) or "late"
    ).set_name("inner")
    outer = RecursiveFuture(lambda: inner).set_name("outer")

    with RecursivePool(1) as pool:
        try:
            evaluation = pool.submit(outer)
            assert started.wait(2)
            assert evaluation.cancel() is True
            assert inner.cancelled()
            assert outer.result(timeout=1) is inner
            with pytest.raises(concurrent.futures.CancelledError):
                evaluation.result(timeout=1)
        finally:
            gate.set()
    assert inner.cancelled()


def test_evaluation_cancel_does_not_cancel_overlapping_direct_execution():
    gates = [threading.Event(), threading.Event()]
    started = [threading.Event(), threading.Event()]
    reports = []
    results = []
    lock = threading.Lock()
    calls = 0

    def body():
        nonlocal calls
        with lock:
            calls += 1
            index = calls - 1
        started[index].set()
        gates[index].wait(5)
        return f"call-{index + 1}"

    node = RecursiveFuture(body, on_attempt=lambda *report: reports.append(report))
    with RecursivePool(1) as pool:
        worker = None
        try:
            evaluation = pool.submit(node)
            assert started[0].wait(2)
            worker = threading.Thread(target=_run_direct, args=(node, results))
            worker.start()
            assert started[1].wait(2)
            assert evaluation.cancel() is True
            assert [report[1] for report in reports] == ["cancelled"]
            assert not node.done()
            gates[0].set()
            gates[1].set()
            worker.join(5)
            assert results == ["call-2"]
            assert node.result(timeout=1) == "call-2"
        finally:
            for gate in gates:
                gate.set()
            if worker is not None:
                worker.join(5)


def test_evaluation_cancel_leaves_other_active_evaluation_and_plain_future_untouched():
    first_gate = threading.Event()
    second_gate = threading.Event()
    first_started = threading.Event()
    second_started = threading.Event()
    def first_body():
        first_started.set()
        first_gate.wait(5)
        return "first"

    def second_body():
        second_started.set()
        second_gate.wait(5)
        return "second"

    first = RecursiveFuture(first_body)
    second = RecursiveFuture(second_body)
    plain = concurrent.futures.Future()
    waiting = RecursiveFuture(lambda value: value, plain)

    with RecursivePool(2) as pool:
        try:
            first_evaluation = pool.submit(first)
            second_evaluation = pool.submit(second)
            waiting_evaluation = pool.submit(waiting)
            assert first_started.wait(2) and second_started.wait(2)
            assert first_evaluation.cancel() is True
            assert waiting_evaluation.cancel() is True
            assert first.cancelled()
            assert not second.done()
            assert not plain.done()
            second_gate.set()
            assert second_evaluation.result(timeout=2) == "second"
            plain.set_result("external")
            assert plain.result() == "external"
        finally:
            first_gate.set()
            second_gate.set()
            if not plain.done():
                plain.set_result("external")


def test_active_evaluation_cancel_stops_retries_discards_late_result_and_balances_hooks():
    gate = threading.Event()
    started = threading.Event()
    calls = []
    reports = []
    events = []

    def body():
        calls.append(1)
        started.set()
        gate.wait(5)
        raise ValueError("late failure")

    node = RecursiveFuture(
        body,
        retries=3,
        on_attempt=lambda *report: reports.append(report),
        on_start=lambda _node: events.append("start"),
        on_end=lambda _node: events.append("end"),
        on_error=lambda _node, error: events.append(error),
    )
    pool = RecursivePool(1)
    try:
        evaluation = pool.submit(node)
        assert started.wait(2)
        assert evaluation.cancel() is True
        assert node.cancelled()
        assert [report[1] for report in reports] == ["cancelled"]
        assert events == ["start", "end"]
        with pytest.raises(concurrent.futures.CancelledError):
            evaluation.result(timeout=1)
    finally:
        gate.set()
        pool.close()
    assert calls == [1]
    assert node.cancelled()
    assert [report[1] for report in reports] == ["cancelled"]
    assert events == ["start", "end"]


def test_cancel_after_timeout_keeps_claim_until_abandoned_body_exits():
    release = threading.Event()
    timed_out = threading.Event()
    calls = []
    lock = threading.Lock()

    def body():
        with lock:
            calls.append(1)
            index = len(calls)
        if index == 1:
            release.wait(5)
        return f"value-{index}"

    def report(_attempt, status, _error, _duration):
        if status == "timeout":
            timed_out.set()

    node = RecursiveFuture(body, timeout=0.05, retries=1, retry_delay=10, on_attempt=report)
    pool = RecursivePool(1)
    forced = None
    try:
        evaluation = pool.submit(node)
        assert timed_out.wait(2)
        assert evaluation.cancel() is True
        assert node.cancelled()
        node.clear_state()
        with pytest.raises(BusyStepError):
            pool.submit(node).result(timeout=1)
        forced = pool.submit(node, force=True)
        assert not forced.done()
        release.set()
        assert forced.result(timeout=2) == "value-2"
    finally:
        release.set()
        if forced is not None:
            forced.result(timeout=2)
        pool.close()
    assert calls == [1, 1]


def test_evaluation_process_cancel_terminates_and_reaps_before_return(tmp_path):
    marker = tmp_path / "process-marker"
    node = RecursiveFuture(_process_sleep_then_mark, 1.0, str(marker), process=True)
    pool = RecursivePool(1)
    try:
        evaluation = pool.submit(node)
        assert _wait_for_file(marker)
        pid = int(marker.read_text())
        assert evaluation.cancel() is True
        assert not _process_alive(pid)
        assert node.cancelled()
    finally:
        pool.close()
    assert marker.read_text() != "finished"


def test_process_spawn_registration_and_cancel_are_atomic(monkeypatch):
    entered = threading.Event()
    release = threading.Event()
    cancel_returned = threading.Event()
    results = []
    processes = []
    original_process = SPAWN.Process

    class ProcessProxy:
        def __init__(self, proc):
            self._proc = proc

        def start(self):
            self._proc.start()
            entered.set()
            release.wait(5)

        def __getattr__(self, name):
            return getattr(self._proc, name)

    def process_factory(*args, **kwargs):
        proc = ProcessProxy(original_process(*args, **kwargs))
        processes.append(proc)
        return proc

    monkeypatch.setattr(SPAWN, "Process", process_factory)
    node = RecursiveFuture(_process_sleep, 5.0, process=True)
    worker = threading.Thread(target=_run_direct, args=(node, results))
    worker.start()
    assert entered.wait(5), results

    def cancel():
        node.cancel()
        cancel_returned.set()

    canceller = threading.Thread(target=cancel)
    canceller.start()
    returned_before_release = cancel_returned.wait(0.2)
    try:
        if returned_before_release:
            assert not processes[0].is_alive()
    finally:
        release.set()
        canceller.join(5)
        node.cancel()
        worker.join(5)
    assert cancel_returned.is_set()
    assert not processes[0].is_alive()
    assert isinstance(results[0], concurrent.futures.CancelledError)


def test_reentrant_cancel_during_process_pickling_cannot_deadlock_or_spawn(monkeypatch):
    reducing = threading.Event()
    cancel_returned = threading.Event()
    process_started = threading.Event()
    results = []
    original_process = SPAWN.Process

    class ProcessProxy:
        def __init__(self, proc):
            self._proc = proc

        def start(self):
            process_started.set()
            self._proc.start()

        def __getattr__(self, name):
            return getattr(self._proc, name)

    def process_factory(*args, **kwargs):
        return ProcessProxy(original_process(*args, **kwargs))

    monkeypatch.setattr(SPAWN, "Process", process_factory)
    function = _CancelDuringReduce(reducing, cancel_returned)
    node = RecursiveFuture(function, process=True)
    function.node = node
    worker = threading.Thread(target=_run_direct, args=(node, results), daemon=True)
    worker.start()

    assert reducing.wait(2), results
    assert cancel_returned.wait(2), "watchdog: reentrant cancellation deadlocked"
    worker.join(2)
    assert not worker.is_alive()
    assert not process_started.is_set()
    assert isinstance(results[0], concurrent.futures.CancelledError)


def test_pool_close_cancels_then_waits_for_executor(monkeypatch):
    gate = threading.Event()
    started = threading.Event()
    shutdown_started = threading.Event()
    side_effects = []
    closing_done = threading.Event()

    def body():
        started.set()
        gate.wait(5)
        side_effects.append("late")
        return "late"

    node = RecursiveFuture(body)
    pool = RecursivePool(1)
    evaluation = pool.submit(node)
    assert started.wait(2)
    original_shutdown = pool._executor.shutdown

    def shutdown(*args, **kwargs):
        shutdown_started.set()
        return original_shutdown(*args, **kwargs)

    monkeypatch.setattr(pool._executor, "shutdown", shutdown)

    def close():
        pool.close()
        closing_done.set()

    closer = threading.Thread(target=close)
    closer.start()
    try:
        assert shutdown_started.wait(2)
        assert closer.is_alive()
        assert evaluation.cancelled()
    finally:
        gate.set()
        closer.join(5)
    assert closing_done.is_set()
    assert side_effects == ["late"]
    assert node.cancelled()
