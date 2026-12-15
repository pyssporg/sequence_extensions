"""The runnable examples are part of the test suite.

Every runnable example under ``packages/futures/examples/`` is executed here and
checked against the behaviour the usage documentation promises.  An example
with a ``main()`` runs in-process; a CLI example would run as a subprocess.  If
an example drifts from the library, these tests fail before the documentation
can rot.
"""

from __future__ import annotations

from packages.futures.examples import attempts, graph_futures, mechanics, process_future


def test_graph_futures_example(capsys):
    result = graph_futures.main()
    out = capsys.readouterr().out

    assert result == {
        "diamond": 50,
        "chained": 20,
        "plain_future": 20,
        "error": "ZeroDivisionError",
        "timeout": "TimeoutError",
    }
    assert "diamond:  50" in out
    assert "chained:  20" in out
    assert "plain:    20" in out
    assert "node error: ZeroDivisionError" in out
    assert "timeout:    TimeoutError" in out


def test_attempts_example(capsys):
    result = attempts.main()
    out = capsys.readouterr().out

    assert result == {
        "retried": 3,
        "retry_statuses": [(1, "error"), (2, "error"), (3, "ok")],
        "timeout_retry": "ok",
        "timeout_statuses": [(1, "timeout", "TimeoutError"), (2, "ok", None)],
        "guard_rejected": "guard refused wait",
        "guard_result": "released",
        "pending_cancel": True,
        "pending_cancelled": True,
        "blocker": "blocked",
        "pending_ran": False,
        "running_cancel": True,
        "node_cancelled": True,
        "dependent_cancelled": True,
        "running_result": "CancelledError",
        "cancel_statuses": [(1, "cancelled")],
        "runs": 1,
        "process_retry": 2,
        "process_statuses": [(1, "error"), (2, "ok")],
    }
    assert "retried:          3" in out
    assert "retry statuses:   [(1, 'error'), (2, 'error'), (3, 'ok')]" in out
    assert "timeout retry:    ok" in out
    assert "timeout statuses: [(1, 'timeout', 'TimeoutError'), (2, 'ok', None)]" in out
    assert "guard:            guard refused wait -> released" in out
    assert "pending cancel:   True ran: False" in out
    assert "running cancel:   True True True CancelledError" in out
    assert "cancel statuses:  [(1, 'cancelled')]" in out
    assert "process retry:    2 [(1, 'error'), (2, 'ok')]" in out


def test_process_future_example(capsys):
    result = process_future.main()
    out = capsys.readouterr().out

    assert result == {
        "doubled": 42,
        "timeout": "attempt 1 exceeded 0.5 s; child killed",
        "timeout_attempts": 1,
        "timeout_marker": False,
        "timeout_statuses": [(1, "timeout", "TimeoutError")],
        "retried": 3,
        "retry_attempts": 3,
        "retry_statuses": [(1, "error"), (2, "error"), (3, "ok")],
        "cancel_return": True,
        "cancel_result": "CancelledError",
        "cancel_marker": False,
        "kill_result": "CancelledError",
        "kill_marker": False,
        "kill_cancelled": True,
        "children_left": 0,
    }
    assert "doubled:          42" in out
    assert "timeout:          attempt 1 exceeded 0.5 s; child killed" in out
    assert "timeout attempts: 1" in out
    assert "timeout marker:   False" in out
    assert "timeout statuses: [(1, 'timeout', 'TimeoutError')]" in out
    assert "retried:          3 attempts: 3" in out
    assert "retry statuses:   [(1, 'error'), (2, 'error'), (3, 'ok')]" in out
    assert "cancel:           True CancelledError marker: False" in out
    assert "kill:             CancelledError marker: False cancelled: True" in out
    assert "children left:    0" in out


def test_mechanics_example(capsys):
    from sequence_extensions.futures.mechanics import ErrorValue

    result = mechanics.main()
    out = capsys.readouterr().out

    assert result == {
        "timed_ok": ("ok", 42),
        "timed_error": ("error", "ValueError"),
        "timed_out": "timed_out",
        "error_value": ErrorValue(type="ValueError", message="bad 7"),
        "wrapped_ok": 42,
        "settle_result": (True, False, 5),
        "chain": (7, "ValueError"),
        "chain_cancelled": True,
        "cancel_pending": (2, 1, [True, True]),
        "collected": {"first": 1, "pair": (2, [3, {"leaf": 4}]), "plain": "literal"},
        "wait_all": (None, "late", True, True),
    }
    assert "run_with_timeout: ('ok', 42) ('error', 'ValueError') timed_out" in out
    assert "errors_as_values: ErrorValue(type='ValueError', message='bad 7') 42" in out
    assert "settle_result:    (True, False, 5)" in out
    assert "chain:            (7, 'ValueError') True" in out
    assert "cancel_pending:   (2, 1, [True, True])" in out
    assert (
        "collect:          {'first': 1, 'pair': (2, [3, {'leaf': 4}]), 'plain': 'literal'}" in out
    )
    assert "wait_all:         (None, 'late', True, True)" in out
