"""The runnable examples are part of the test suite.

Every small example function under ``packages/futures/examples/`` is exercised
here, and ``cli.py`` is tested for its dispatch and printing.  If an example
drifts from the library, these tests fail before the documentation can rot.
"""

from __future__ import annotations

import json

from packages.futures.examples import attempts, cli, graph_futures, mechanics, process_future
from sequence_extensions.futures.mechanics import ErrorValue


def test_graph_futures_diamond():
    assert graph_futures.diamond_graph() == 50


def test_graph_futures_chained_future():
    assert graph_futures.chained_future() == 20


def test_graph_futures_plain_future_dependency():
    assert graph_futures.plain_future_dependency() == 20


def test_graph_futures_node_error():
    assert graph_futures.node_error() == "ZeroDivisionError"


def test_graph_futures_wait_timeout():
    assert graph_futures.wait_timeout() == "TimeoutError"


def test_attempts_retry_with_on_attempt():
    assert attempts.retry_with_on_attempt() == (3, [(1, "error"), (2, "error"), (3, "ok")])


def test_attempts_timeout_retry():
    result, statuses = attempts.timeout_retry()
    assert result == "ok"
    assert statuses == [(1, "timeout", "TimeoutError"), (2, "ok", None)]


def test_attempts_guard_rejects_wait():
    assert attempts.guard_rejects_wait() == ("guard refused wait", "released")


def test_attempts_cancel_pending_node():
    assert attempts.cancel_pending_node() == {
        "pending_cancel": True,
        "pending_cancelled": True,
        "blocker": "blocked",
        "pending_ran": False,
    }


def test_attempts_cancel_running_node():
    assert attempts.cancel_running_node() == {
        "running_cancel": True,
        "node_cancelled": True,
        "dependent_cancelled": True,
        "running_result": "CancelledError",
        "cancel_statuses": [(1, "cancelled")],
        "runs": 1,
    }


def test_attempts_process_retry(tmp_path):
    assert attempts.process_retry(tmp_path / "attempts") == (
        2,
        [(1, "error"), (2, "ok")],
    )


def test_process_future_result():
    assert process_future.process_result() == 42


def test_process_future_timeout(tmp_path):
    marker = tmp_path / "timeout-finished"
    assert process_future.process_timeout(marker) == {
        "timeout": "attempt 1 exceeded 0.5 s; child killed",
        "timeout_attempts": 1,
        "timeout_marker": False,
        "timeout_statuses": [(1, "timeout", "TimeoutError")],
    }
    assert not marker.exists()


def test_process_future_retry(tmp_path):
    counter = tmp_path / "attempts"
    assert process_future.process_retry(counter) == {
        "retried": 3,
        "retry_attempts": 3,
        "retry_statuses": [(1, "error"), (2, "error"), (3, "ok")],
    }
    assert counter.read_text() == "3"


def test_process_future_cancel(tmp_path):
    marker = tmp_path / "cancel-finished"
    assert process_future.process_cancel(marker) == {
        "cancel_return": True,
        "cancel_result": "CancelledError",
        "cancel_marker": False,
    }
    assert not marker.exists()


def test_process_future_kill(tmp_path):
    marker = tmp_path / "kill-finished"
    assert process_future.process_kill(marker) == {
        "kill_result": "CancelledError",
        "kill_marker": False,
        "kill_cancelled": True,
    }
    assert not marker.exists()


def test_process_future_no_children_left():
    assert process_future.active_children_count() == 0


def test_mechanics_run_with_timeout_states():
    assert mechanics.run_with_timeout_states() == {
        "timed_ok": ("ok", 42),
        "timed_error": ("error", "ValueError"),
        "timed_out": "timed_out",
    }


def test_mechanics_errors_as_values_results():
    assert mechanics.errors_as_values_results() == {
        "error_value": ErrorValue(type="ValueError", message="bad 7"),
        "wrapped_ok": 42,
    }


def test_mechanics_settle_result_once():
    assert mechanics.settle_result_once() == (True, False, 5)


def test_mechanics_forward_settlement_outcomes():
    assert mechanics.forward_settlement_outcomes() == {
        "forward_settlement": (7, "ValueError"),
        "forward_settlement_cancelled": True,
    }


def test_mechanics_cancel_pending_count():
    assert mechanics.cancel_pending_count() == (2, 1, [True, True])


def test_mechanics_resolve_containers_structure():
    assert mechanics.resolve_containers_structure() == {
        "first": 1,
        "pair": (2, [3, {"leaf": 4}]),
        "plain": "literal",
    }


def test_mechanics_wait_all_ignoring_errors_settles():
    assert mechanics.wait_all_ignoring_errors_settles() == (None, "late", True, True)


def test_cli_dispatches_one_section(capsys):
    result = cli.main(["graph_futures"])
    out = capsys.readouterr().out

    assert result == {
        "graph_futures": {
            "diamond": 50,
            "chained": 20,
            "plain_future": 20,
            "error": "ZeroDivisionError",
            "timeout": "TimeoutError",
        }
    }
    assert "[graph_futures]" in out
    assert "diamond: 50" in out


def test_cli_runs_all_sections_and_writes_out(capsys, tmp_path):
    out_file = tmp_path / "results.json"
    result = cli.main(["--out", str(out_file)])
    out = capsys.readouterr().out

    assert set(result) == {"graph_futures", "attempts", "process_future", "mechanics"}
    assert result["graph_futures"]["diamond"] == 50
    assert result["attempts"]["process_retry"] == 2
    assert result["process_future"]["children_left"] == 0
    assert result["mechanics"]["resolve_containers"] == {
        "first": 1,
        "pair": (2, [3, {"leaf": 4}]),
        "plain": "literal",
    }
    assert "[mechanics]" in out
    written = json.loads(out_file.read_text())
    assert written["process_future"]["doubled"] == 42
    assert process_future.active_children_count() == 0
