"""Future-surface behavior: direct run, inputs, policy, observers, cancellation."""

import concurrent.futures
import threading
import time
from pathlib import Path

import pytest

from sequence_extensions.futures import (
    AttemptPolicy,
    RecursiveFuture,
    UnavailableInputError,
)


def _double(x):
    return x * 2


def _boom():
    raise ValueError("boom")


def _return_future():
    return RecursiveFuture(lambda: 1)


def _sleep_then_mark(seconds, marker):
    time.sleep(seconds)
    Path(marker).write_text("done")
    return "finished"


def test_direct_run_returns_exact_raw_result_and_does_not_resolve_returned_work():
    # CP-093
    inner = RecursiveFuture(lambda: 2)
    outer = RecursiveFuture(lambda: inner)
    result = outer.run()
    assert result is inner
    assert outer.done() and not outer.cancelled()


def test_direct_run_is_fresh_every_call():
    # CP-093
    calls = []

    def body():
        calls.append(1)
        return len(calls)

    node = RecursiveFuture(body)
    assert node.run() == 1
    assert node.run() == 2
    assert calls == [1, 1]


def test_direct_run_rejects_pending_failed_and_cancelled_inputs():
    # CP-093
    body_called = []

    def consume(value):
        body_called.append(value)
        return value

    pending = concurrent.futures.Future()
    node = RecursiveFuture(consume, pending)
    with pytest.raises(UnavailableInputError):
        node.run()
    assert not body_called

    failed = concurrent.futures.Future()
    failed.set_exception(ValueError("no"))
    with pytest.raises(UnavailableInputError):
        RecursiveFuture(consume, failed).run()

    cancelled = concurrent.futures.Future()
    cancelled.cancel()
    with pytest.raises(UnavailableInputError):
        RecursiveFuture(consume, cancelled).run()


def test_direct_run_uses_settled_value_future_inputs():
    # CP-093, CP-094
    source = RecursiveFuture(lambda: 5)
    assert source.run() == 5
    consumer = RecursiveFuture(lambda value: value + 1, source)
    assert consumer.dependencies == [source]
    assert consumer.run() == 6


def test_direct_run_reports_body_error_and_does_not_run_twice():
    # CP-068
    calls = []

    def bad():
        calls.append(1)
        raise ValueError("x")

    node = RecursiveFuture(bad)
    with pytest.raises(ValueError, match="x"):
        node.run()
    assert calls == [1]
    assert node.done() and not node.succeeded()
    with pytest.raises(ValueError, match="x"):
        node.result()


def test_result_inspection_and_wait_timeout_without_stopping_work():
    # CP-068
    gate = threading.Event()
    started = threading.Event()

    def slow():
        started.set()
        gate.wait(3)
        return "value"

    node = RecursiveFuture(slow)
    worker = threading.Thread(target=node.run)
    worker.start()
    assert started.wait(1)
    with pytest.raises(TimeoutError):
        node.result(timeout=0.05)
    assert not node.done()
    gate.set()
    worker.join(2)
    assert node.result(timeout=1) == "value"
    assert node.succeeded()


def test_step_cancel_marks_running_outcome_cancelled():
    # CP-068
    gate = threading.Event()
    started = threading.Event()
    reports = []

    def slow():
        started.set()
        gate.wait(3)
        return "late"

    node = RecursiveFuture(slow, on_attempt=lambda *args: reports.append(args))
    worker = threading.Thread(target=node.run)
    worker.start()
    assert started.wait(1)
    assert node.cancel() is True
    assert node.cancelled() and node.done()
    gate.set()
    worker.join(2)
    assert any(report[1] == "cancelled" for report in reports)
    assert node.cancel() is False


def test_unrun_result_raises_runtime_error():
    # CP-068
    node = RecursiveFuture(lambda: 1)
    with pytest.raises(RuntimeError):
        node.result()
    with pytest.raises(RuntimeError):
        node.exception()
    with pytest.raises(RuntimeError):
        node.add_done_callback(lambda _node: None)


def test_policy_retries_timeout_delay_and_attempt_report():
    # CP-090
    calls = []
    reports = []
    gate = threading.Event()

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            gate.wait(0.2)
        if len(calls) < 3:
            raise ValueError("again")
        return "ok"

    policy = AttemptPolicy(
        timeout=0.05,
        retries=2,
        retry_delay=0.01,
        on_attempt=lambda *args: reports.append(args),
    )
    node = RecursiveFuture(flaky, policy=policy)
    assert node.run() == "ok"
    assert len(calls) == 3
    statuses = [report[1] for report in reports]
    assert statuses == ["timeout", "error", "ok"]
    assert all(isinstance(report[3], float) for report in reports)


def test_policy_validation_and_mutually_exclusive_options():
    # CP-090
    with pytest.raises(ValueError):
        AttemptPolicy(timeout=0)
    with pytest.raises(ValueError):
        AttemptPolicy(retries=-1)
    with pytest.raises(ValueError):
        AttemptPolicy(retry_delay=-0.1)
    with pytest.raises(TypeError):
        AttemptPolicy(on_attempt=3)
    with pytest.raises(TypeError):
        RecursiveFuture(lambda: None, timeout=1, policy=AttemptPolicy())
    with pytest.raises(TypeError):
        RecursiveFuture(lambda: None, on_start=3)
    assert AttemptPolicy().retries == 0


def test_observer_hooks_fire_and_are_safe():
    # CP-089
    events = []

    def body():
        events.append("body")
        return 1

    node = RecursiveFuture(
        body,
        on_start=lambda n: (_ for _ in ()).throw(RuntimeError("ignored")),
        on_end=lambda n: events.append("end"),
    )
    assert node.run() == 1
    assert "body" in events and "end" in events

    errors = []

    def bad():
        raise ValueError("bad")

    node2 = RecursiveFuture(
        bad,
        on_error=lambda n, exc: errors.append(exc),
        on_end=lambda n: errors.append("end"),
    )
    with pytest.raises(ValueError):
        node2.run()
    assert isinstance(errors[0], ValueError) and errors[1] == "end"


def test_override_input_and_dependency_revision():
    # CP-091
    def combine(a, b=2):
        return a + b

    base = RecursiveFuture(lambda: 10)
    first = RecursiveFuture(lambda: 1)
    assert base.run() == 10
    assert first.run() == 1
    node = RecursiveFuture(combine, first, b=base)
    assert node.run() == 11
    node.override(a=5)
    assert node.revision == 1
    assert node.dependencies == [base]
    assert node.run() == 15
    node.override(b=3)
    assert node.run() == 8
    node.reset_input("b")
    assert node.run() == 15
    node.override_arguments(100)
    assert node.arguments == {0: 100}
    assert node.run() == 102
    node.reset_arguments()
    assert node.run() == 11


def test_override_rejects_reserved_and_unknown_names():
    # CP-091
    node = RecursiveFuture(lambda x: x, 1)
    with pytest.raises(TypeError):
        node.override(timeout=1)
    with pytest.raises(TypeError):
        node.override(missing=1)


def test_clear_state_blocks_late_settlement_and_keeps_inputs():
    # CP-101
    gate = threading.Event()
    started = threading.Event()

    def slow():
        started.set()
        gate.wait(3)
        return "old"

    node = RecursiveFuture(slow)
    worker = threading.Thread(target=node.run)
    worker.start()
    assert started.wait(1)
    inputs_before = dict(node.arguments)
    assert node.clear_state() is node
    assert not node.done()
    gate.set()
    worker.join(2)
    assert not node.done()
    assert dict(node.arguments) == inputs_before
    assert node.clear_state() is node


def test_clear_state_erases_failure_origin_and_done_outcome():
    # CP-101
    node = RecursiveFuture(_boom)
    with pytest.raises(ValueError):
        node.run()
    assert node.done()
    node.clear_state()
    assert not node.done()


def test_clear_state_validation():
    # CP-101
    node = RecursiveFuture(lambda: 1)
    assert node.clear_state() is node
    with pytest.raises(RuntimeError):
        node.result()


def test_process_mode_success_and_future_return_rejection(tmp_path):
    # CP-090
    node = RecursiveFuture(_double, 21, process=True)
    assert node.run() == 42

    returner = RecursiveFuture(_return_future, process=True)
    with pytest.raises(TypeError):
        returner.run()


def test_process_timeout_kills_child(tmp_path):
    # CP-090
    marker = tmp_path / "marker"
    node = RecursiveFuture(
        _sleep_then_mark, 1.0, str(marker), process=True, timeout=0.1
    )
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        node.run()
    assert time.monotonic() - started < 1.0
    assert not marker.exists()


def test_process_cancel_kills_child(tmp_path):
    # CP-068
    marker = tmp_path / "marker"
    node = RecursiveFuture(_sleep_then_mark, 2.0, str(marker), process=True)
    worker = threading.Thread(target=node.run)
    worker.start()
    time.sleep(0.25)
    node.cancel()
    worker.join(2)
    assert node.cancelled()
    assert not marker.exists()


def test_add_done_callback_receives_node():
    # CP-068
    seen = []
    node = RecursiveFuture(lambda: 3)
    node.run()
    node.add_done_callback(lambda completed: seen.append(completed))
    assert seen == [node]
