"""Future-surface behavior: direct run, inputs, policy, observers, cancellation."""

import concurrent.futures
import os
import pickle
import threading
import time
from pathlib import Path

import pytest

from sequence_extensions.futures import (
    AttemptPolicy,
    Evaluation,
    RecursiveFuture,
    RecursivePool,
    UnavailableInputError,
)


def _double(x):
    return x * 2


def _run_ignoring_cancelled(node):
    try:
        node.run()
    except concurrent.futures.CancelledError:
        pass


def _boom():
    raise ValueError("boom")


def _return_future():
    return RecursiveFuture(lambda: 1)


def _sleep_then_mark(seconds, marker):
    time.sleep(seconds)
    Path(marker).write_text("done")
    return "finished"


def _raise_process_value_error():
    raise ValueError("process boom")


def _return_unpicklable():
    return threading.Lock()


def _raise_unpicklable_exception():
    raise ValueError(threading.Lock())


def _mark_and_exit_child(marker):
    Path(marker).write_text("ran")
    os._exit(1)


def _triple(x):
    return x * 3


def _nested_pool_triples(values):
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=1) as pool:
        return list(pool.map(_triple, values))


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
    worker = threading.Thread(target=_run_ignoring_cancelled, args=(node,))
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
    with pytest.raises(TypeError):
        RecursiveFuture(lambda: None, on_resolved=3)
    assert AttemptPolicy().retries == 0


def test_on_resolved_fires_only_for_pool_evaluation():
    events = []
    step = RecursiveFuture(lambda: 1, on_resolved=lambda *args: events.append(args))
    assert step.run() == 1
    assert events == []
    with RecursivePool(1) as pool:
        assert pool.result(step) == 1
    assert len(events) == 1
    assert events[0][0] is step and events[0][1:4] == ("ok", 1, None)
    assert events[0][4] is None


def test_on_resolved_callback_exception_is_isolated_and_repeats_per_evaluation():
    def noisy(*_args):
        raise RuntimeError("ignored")

    assert RecursiveFuture(lambda: 1, on_resolved=noisy).run() == 1
    node = RecursiveFuture(lambda: 1, on_resolved=noisy)
    events = []
    observed = RecursiveFuture(lambda: 2, on_resolved=lambda *args: events.append(args[1]))
    with RecursivePool(1) as pool:
        assert pool.result(node) == 1
        assert pool.result(node) == 1
        assert pool.result(observed) == 2
        assert pool.result(observed) == 2
    assert events == ["ok", "ok"]


def test_override_policy_changes_effective_policy_and_preserves_on_attempt():
    calls = []
    reports = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ValueError("again")
        return "ok"

    def observe(*args):
        reports.append(args)

    node = RecursiveFuture(flaky, retries=0, on_attempt=observe)
    assert isinstance(node.policy, AttemptPolicy)
    assert node.policy.retries == 0
    with pytest.raises(ValueError, match="again"):
        node.run()
    assert calls == [1]
    assert node.override_policy(retries=2, retry_delay=0) is node
    assert node.policy.retries == 2
    assert node.policy.retry_delay == 0.0
    assert node.policy.on_attempt is observe
    assert node.revision == 1
    assert node.run() == "ok"
    assert len(calls) == 3
    assert [report[1] for report in reports] == ["error", "error", "ok"]

    node.override_policy(timeout=0.5)
    assert node.policy.timeout == 0.5
    assert node.policy.retries == 2 and node.policy.retry_delay == 0.0
    node.override_policy(timeout=None)
    assert node.policy.timeout is None
    node.override_policy(retries=0, retry_delay=0.25)
    assert node.policy.retries == 0 and node.policy.retry_delay == 0.25
    assert node.policy.on_attempt is observe
    with pytest.raises(AttributeError):
        node.policy = AttemptPolicy()


def test_reset_policy_restores_construction_policy_and_invalidates():
    reports = []

    def observe(*args):
        reports.append(args)

    node = RecursiveFuture(
        lambda: 42,
        timeout=2.0,
        retries=1,
        retry_delay=0.5,
        on_attempt=observe,
    )
    assert node.run() == 42
    assert node.done()
    revision = node.revision
    node.override_policy(timeout=2.0)
    assert node.revision == revision + 1
    assert not node.done()
    node.override_policy(timeout=None, retries=0)
    revision = node.revision
    assert node.reset_policy() is node
    assert node.revision == revision + 1
    assert node.policy.timeout == 2.0
    assert node.policy.retries == 1
    assert node.policy.retry_delay == 0.5
    assert node.policy.on_attempt is observe
    assert not node.done()
    with pytest.raises(RuntimeError):
        node.result()
    assert node.run() == 42
    revision = node.revision
    assert node.reset_policy() is node
    assert node.revision == revision + 1
    assert node.policy.timeout == 2.0
    assert not node.done()


def test_override_policy_validation_mutates_nothing():
    node = RecursiveFuture(lambda: 1, timeout=1.0, retries=1, retry_delay=0.25)
    assert node.run() == 1
    policy = node.policy
    revision = node.revision
    for kwargs in (
        {"timeout": 0},
        {"timeout": -1},
        {"timeout": float("inf")},
        {"timeout": float("nan")},
        {"timeout": True},
        {"retries": -1},
        {"retries": True},
        {"retries": 1.5},
        {"retries": 1.0},
        {"retry_delay": -0.1},
        {"retry_delay": float("inf")},
        {"retry_delay": float("nan")},
        {"retry_delay": True},
    ):
        with pytest.raises(ValueError):
            node.override_policy(**kwargs)
        assert node.policy == policy
        assert node.revision == revision
        assert node.done() and node.result() == 1
    with pytest.raises(TypeError):
        node.override_policy(bogus=1)
    assert node.policy == policy
    assert node.revision == revision
    assert node.done()


def test_override_policy_after_settled_outcome_clears_state_and_allows_next_run():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            raise ValueError("once")
        return "ok"

    node = RecursiveFuture(flaky)
    with pytest.raises(ValueError, match="once"):
        node.run()
    assert node.done() and isinstance(node.exception(), ValueError)
    node.override_policy(retries=1)
    assert not node.done()
    with pytest.raises(RuntimeError):
        node.result()
    with pytest.raises(RuntimeError):
        node.exception()
    assert node.run() == "ok"
    assert len(calls) == 2

    started = threading.Event()
    gate = threading.Event()
    error = ValueError("origin")

    def bad():
        started.set()
        gate.wait(5)
        raise error

    failed = RecursiveFuture(bad).set_name("failed")
    dependent = RecursiveFuture(lambda value: value, failed).set_name("dependent")
    with RecursivePool(2) as pool:
        try:
            evaluation = pool.submit(dependent)
            assert started.wait(2)
            gate.set()
            with pytest.raises(concurrent.futures.CancelledError):
                evaluation.result(timeout=2)
            assert dependent.cancelled()
            assert dependent.failure_origin is not None
            dependent.override_policy(retries=1)
            assert not dependent.done()
            assert dependent.failure_origin is None
            dependent.override_arguments(7)
            assert dependent.run() == 7
        finally:
            gate.set()


def test_running_attempt_keeps_start_policy_across_override():
    calls = []
    started = threading.Event()
    gate = threading.Event()

    def body():
        calls.append(1)
        if len(calls) == 1:
            started.set()
            gate.wait(5)
        if len(calls) < 4:
            raise ValueError("again")
        return "ok"

    node = RecursiveFuture(body, retries=0)
    errors = []

    def target():
        try:
            node.run()
        except BaseException as exc:
            errors.append(exc)

    worker = threading.Thread(target=target)
    worker.start()
    try:
        assert started.wait(2)
        assert node.override_policy(retries=5, retry_delay=0) is node
        assert node.policy.retries == 5
    finally:
        gate.set()
    worker.join(2)
    assert len(errors) == 1 and isinstance(errors[0], ValueError)
    assert calls == [1]
    assert node.run() == "ok"
    assert len(calls) == 4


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
    results = []
    worker = threading.Thread(target=lambda: results.append(node.run()))
    worker.start()
    assert started.wait(1)
    inputs_before = dict(node.arguments)
    assert node.clear_state() is node
    assert not node.done()
    gate.set()
    worker.join(2)
    assert results == ["old"]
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


def test_process_step_can_spawn_a_nested_process_pool():
    # Regression: a daemonic attempt child forbids nested pools (grid sweep).
    node = RecursiveFuture(_nested_pool_triples, [1, 2, 3], process=True)
    assert node.run() == [3, 6, 9]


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
    worker = threading.Thread(target=_run_ignoring_cancelled, args=(node,))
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


def test_override_while_running_lets_old_waiter_settle_without_clobbering_state():
    # CP-091, CP-101
    started = threading.Event()
    gate = threading.Event()

    def combine(a, b):
        started.set()
        gate.wait(5)
        return a + b

    node = RecursiveFuture(combine, 1, b=2)
    results = []
    worker = threading.Thread(target=lambda: results.append(node.run()))
    worker.start()
    try:
        assert started.wait(2)
        node.override(b=10)
        assert node.revision == 1
        assert node.arguments == {0: 1, "b": 10}
    finally:
        gate.set()
    worker.join(2)
    assert results == [3]
    assert not node.done()
    with pytest.raises(RuntimeError):
        node.result()
    assert node.arguments == {0: 1, "b": 10}
    assert node.run() == 11


def test_done_callback_sees_atomic_returned_dependency():
    # CP-088, CP-093
    started = threading.Event()
    gate = threading.Event()
    inner = RecursiveFuture(lambda: 1).set_name("inner")

    def body():
        started.set()
        gate.wait(5)
        return inner

    node = RecursiveFuture(body).set_name("outer")
    seen = []
    worker = threading.Thread(target=node.run)
    worker.start()
    try:
        assert started.wait(2)
        node.add_done_callback(lambda n: seen.append((n.returned_dependency, n.done())))
    finally:
        gate.set()
    worker.join(2)
    assert seen == [(inner, True)]
    assert node.returned_dependency is inner


def test_failed_dependency_cancellation_records_origin_before_callbacks():
    # CP-105
    started = threading.Event()
    gate = threading.Event()
    error = ValueError("origin")
    seen = []
    observed = threading.Event()

    def bad():
        started.set()
        gate.wait(5)
        raise error

    failed = RecursiveFuture(bad).set_name("failed")
    dependent = RecursiveFuture(lambda value: value, failed).set_name("dependent")

    def observe(_node):
        seen.append((dependent.cancelled(), dependent.failure_origin))
        observed.set()

    with RecursivePool(2) as pool:
        try:
            evaluation = pool.submit(dependent)
            assert started.wait(2)
            failed.add_done_callback(observe)
            gate.set()
            with pytest.raises(concurrent.futures.CancelledError):
                evaluation.result(timeout=2)
            assert observed.wait(2)
        finally:
            gate.set()
    cancelled, origin = seen[0]
    assert cancelled is True
    assert origin is not None and origin.step is failed and origin.error is error


def test_hook_attempt_and_done_callback_exact_order_and_isolation():
    # CP-089, CP-068
    events = []

    def body():
        events.append("body")
        return 1

    def on_start(node):
        events.append("start")
        node.add_done_callback(
            lambda _n: (_ for _ in ()).throw(RuntimeError("callback boom"))
        )
        node.add_done_callback(lambda _n: events.append("done"))

    def on_attempt(*_args):
        events.append("attempt")
        raise RuntimeError("attempt boom")

    node = RecursiveFuture(
        body,
        on_start=on_start,
        on_attempt=on_attempt,
        on_end=lambda _n: events.append("end"),
    )
    assert node.run() == 1
    assert events == ["start", "body", "attempt", "done", "end"]


def test_failure_hook_attempt_and_done_callback_exact_order():
    # CP-089, CP-068
    events = []

    def bad():
        events.append("body")
        raise ValueError("bad")

    def on_start(node):
        events.append("start")
        node.add_done_callback(lambda _n: events.append("done"))

    def on_error(_node, error):
        events.append(("error", type(error).__name__))

    node = RecursiveFuture(
        bad,
        on_start=on_start,
        on_attempt=lambda *_args: events.append("attempt"),
        on_error=on_error,
        on_end=lambda _n: events.append("end"),
    )
    with pytest.raises(ValueError):
        node.run()
    assert events == [
        "start",
        "body",
        "attempt",
        "done",
        ("error", "ValueError"),
        "end",
    ]


def test_override_and_reset_positional_only_and_keyword_only_inputs():
    # CP-091
    def posonly(a, /, b):
        return a, b

    def kwonly(a, *, b=2):
        return a, b

    node = RecursiveFuture(posonly, 1, 2)
    node.override(a=10, b=20)
    assert node.arguments == {0: 10, 1: 20}
    node.reset_input("a")
    assert node.arguments == {0: 1, 1: 20}
    assert node.run() == (1, 20)
    node.reset_input("b")
    assert node.arguments == {0: 1, 1: 2}

    keyword = RecursiveFuture(kwonly, 1)
    keyword.override(b=5)
    assert keyword.arguments == {0: 1, "b": 5}
    assert keyword.run() == (1, 5)
    keyword.reset_input("b")
    assert keyword.arguments == {0: 1}
    assert keyword.run() == (1, 2)


def test_public_arguments_and_dependencies_are_read_only_snapshots():
    # CP-091, CP-094
    dep = RecursiveFuture(lambda: 1).set_name("dep")
    node = RecursiveFuture(lambda a, b=2: a + b, dep, b=3).set_name("node")
    arguments = node.arguments
    arguments[0] = "changed"
    arguments["b"] = 99
    assert node.arguments == {0: dep, "b": 3}
    dependencies = node.dependencies
    dependencies.clear()
    assert node.dependencies == [dep]
    assert node.declared_dependencies == (dep,)
    with pytest.raises(AttributeError):
        node.arguments = {}
    with pytest.raises(AttributeError):
        node.dependencies = []


def test_public_surface_hardening_omits_outcome_for_and_keeps_policy_helpers_private():
    assert not hasattr(Evaluation, "outcome_for")
    assert "outcome_for" not in Evaluation.__dict__
    public_callables = {
        name
        for name in dir(AttemptPolicy)
        if not name.startswith("_") and callable(getattr(AttemptPolicy, name))
    }
    assert public_callables == {"resolve"}


def test_process_error_preserves_type_and_message():
    # CP-090
    node = RecursiveFuture(_raise_process_value_error, process=True)
    with pytest.raises(ValueError, match="process boom"):
        node.run()
    assert isinstance(node.exception(), ValueError)


def test_process_rejects_unpicklable_result_and_exception():
    # CP-090
    result_node = RecursiveFuture(_return_unpicklable, process=True)
    with pytest.raises(pickle.PicklingError, match="process boundary"):
        result_node.run()
    error_node = RecursiveFuture(_raise_unpicklable_exception, process=True)
    with pytest.raises(pickle.PicklingError, match="process boundary"):
        error_node.run()


def test_process_child_exit_without_result_raises_child_process_error(tmp_path):
    # CP-090
    marker = tmp_path / "child-ran"
    node = RecursiveFuture(_mark_and_exit_child, str(marker), process=True)
    with pytest.raises(ChildProcessError, match="child exited with code"):
        node.run()
    assert marker.exists()


def test_post_start_cancel_reports_start_and_end_without_error():
    # CP-089, CP-068
    started = threading.Event()
    release = threading.Event()
    events = []
    errors = []

    def slow():
        started.set()
        release.wait(5)
        return "late"

    node = RecursiveFuture(
        slow,
        on_start=lambda node: events.append("start"),
        on_end=lambda node: events.append("end"),
        on_error=lambda node, exc: errors.append(exc),
    )

    def target():
        try:
            node.run()
        except concurrent.futures.CancelledError:
            pass

    worker = threading.Thread(target=target)
    worker.start()
    try:
        assert started.wait(2)
        assert node.cancel() is True
    finally:
        release.set()
    worker.join(2)
    assert node.cancelled()
    assert events == ["start", "end"]
    assert errors == []


def test_repeated_execution_refires_observers():
    # CP-089
    events = []

    def body():
        events.append("body")
        return 1

    node = RecursiveFuture(
        body,
        on_start=lambda node: events.append("start"),
        on_end=lambda node: events.append("end"),
        on_error=lambda node, exc: events.append("error"),
    )
    assert node.run() == 1
    assert node.run() == 1
    assert events == ["start", "body", "end", "start", "body", "end"]


def test_all_attempts_timeout_final_failure_is_timeout():
    # CP-090
    calls = []
    reports = []
    release = threading.Event()

    def slow():
        calls.append(1)
        release.wait(5)
        return "late"

    node = RecursiveFuture(
        slow,
        timeout=0.1,
        retries=1,
        on_attempt=lambda *args: reports.append(args),
    )
    try:
        with pytest.raises(TimeoutError):
            node.run()
    finally:
        release.set()
    assert len(calls) == 2
    assert [report[1] for report in reports] == ["timeout", "timeout"]
    assert all(isinstance(report[2], TimeoutError) for report in reports)
    assert isinstance(node.exception(), TimeoutError)


def test_cancel_during_retry_delay_ends_wait_without_second_attempt():
    # CP-090, CP-068
    calls = []
    reports = []
    first_attempt = threading.Event()
    results = []

    def failing():
        calls.append(1)
        raise ValueError("transient")

    def observe(*args):
        reports.append(args)
        first_attempt.set()

    node = RecursiveFuture(
        failing,
        retries=1,
        retry_delay=10.0,
        on_attempt=observe,
    )

    def target():
        try:
            results.append(("value", node.run()))
        except BaseException as exc:
            results.append(("error", exc))

    worker = threading.Thread(target=target)
    worker.start()
    assert first_attempt.wait(2)
    started_cancel = time.monotonic()
    assert node.cancel() is True
    worker.join(2)
    elapsed = time.monotonic() - started_cancel
    assert not worker.is_alive()
    assert elapsed < 2
    assert calls == [1]
    assert [report[1] for report in reports] == ["error"]
    assert node.cancelled() and node.done()
    assert isinstance(results[0][1], concurrent.futures.CancelledError)


def test_is_dependency_recognizes_steps_and_plain_futures():
    step = RecursiveFuture(lambda: 1)
    plain = concurrent.futures.Future()
    assert RecursiveFuture.is_dependency(step) is True
    assert RecursiveFuture.is_dependency(plain) is True
    assert RecursiveFuture.is_dependency(1) is False
    assert RecursiveFuture.is_dependency([step]) is False


def test_base_exception_from_body_is_wrapped_in_runtime_error():
    def interrupt():
        raise KeyboardInterrupt("stop")

    node = RecursiveFuture(interrupt)
    with pytest.raises(RuntimeError, match="KeyboardInterrupt"):
        node.run()
    assert isinstance(node.exception(), RuntimeError)

    def exit_now():
        raise SystemExit(2)

    with pytest.raises(RuntimeError, match="SystemExit"):
        RecursiveFuture(exit_now).run()


def test_parameters_introspection_reports_supplied_values_and_dependencies():
    def combine(a: int, b=2, *, c: str = "x"):
        return a, b, c

    dep = RecursiveFuture(lambda: 10)
    node = RecursiveFuture(combine, dep, c="y")
    specs = {item["name"]: item for item in node.parameters}
    assert specs["a"]["type"] == "int" and specs["a"]["required"] is True
    assert specs["a"]["supplied"] is True and specs["a"]["dependency"] is True
    assert specs["a"]["value"] is dep
    assert specs["b"]["has_default"] is True and specs["b"]["supplied"] is False
    assert specs["b"]["value"] == 2 and specs["b"]["dependency"] is False
    assert specs["c"]["supplied"] is True and specs["c"]["value"] == "y"
    assert specs["c"]["kind"] == "keyword_only"
    node.override(b=5)
    assert {item["name"]: item for item in node.parameters}["b"]["value"] == 5
    node.reset_input("b")
    assert {item["name"]: item for item in node.parameters}["b"]["supplied"] is False
    descriptors = RecursiveFuture.describe_parameters(combine)
    assert [item["name"] for item in descriptors] == ["a", "b", "c"]


def test_describe_call_maps_positional_keyword_and_dependencies():
    dep = RecursiveFuture(lambda: 3)

    def combine(a: int, b=2, *, c="x"):
        return a, b, c

    specs = {item["name"]: item for item in RecursiveFuture.describe_call(combine, dep, c="y")}
    assert specs["a"]["supplied"] is True and specs["a"]["dependency"] is True
    assert specs["a"]["value"] is dep and specs["a"]["type"] == "int"
    assert specs["b"]["supplied"] is False and specs["b"]["value"] == 2
    assert specs["c"]["supplied"] is True and specs["c"]["value"] == "y"
    assert specs["c"]["dependency"] is False
