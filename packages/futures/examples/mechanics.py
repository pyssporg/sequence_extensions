"""Generic future mechanics: one small function per helper.

Each function returns a plain value or dict.  The command-line runner is
``cli.py``.
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import Future

from sequence_extensions.futures import mechanics


def _settled(value):
    future = Future()
    future.set_result(value)
    return future


def run_with_timeout_states(value=42, timeout=5.0, slow_timeout=0.05):
    """Show ``run_with_timeout`` value, error, and timed-out states."""

    def boom():
        raise ValueError("boom")

    ok = mechanics.run_with_timeout(lambda: value, timeout)
    failed = mechanics.run_with_timeout(boom, timeout)

    release = threading.Event()
    finished = threading.Event()

    def slow():
        release.wait(5)
        finished.set()
        return "late"

    timed_out = mechanics.run_with_timeout(slow, slow_timeout)
    release.set()
    finished.wait(5)
    return {
        "timed_ok": (ok.state, ok.value),
        "timed_error": (failed.state, type(failed.error).__name__),
        "timed_out": timed_out.state,
    }


def errors_as_values_results(bad_value=7, good_value=21):
    """Convert a raised exception to an ``ErrorValue`` and pass a success through."""

    def fail(value):
        raise ValueError(f"bad {value}")

    wrapped_fail = mechanics.errors_as_values(fail)
    wrapped_ok = mechanics.errors_as_values(lambda value: value * 2)
    return {"error_value": wrapped_fail(bad_value), "wrapped_ok": wrapped_ok(good_value)}


def settle_result_once(value=5, later_value=6):
    """Settle a future once and report whether the second value landed."""
    future = Future()
    first = mechanics.settle_result(future, value)
    second = mechanics.settle_result(future, later_value)
    return first, second, future.result()


def forward_settlement_outcomes(result_value=7):
    """Forward a result, an error, and a cancellation to a target future."""
    source = Future()
    target = mechanics.forward_settlement(source, Future())
    source.set_result(result_value)

    failing_source = Future()
    failing_target = mechanics.forward_settlement(failing_source, Future())
    failing_source.set_exception(ValueError("boom"))

    cancelled_source = Future()
    cancelled_target = mechanics.forward_settlement(cancelled_source, Future())
    cancelled_source.cancel()
    return {
        "forward_settlement": (target.result(), type(failing_target.exception()).__name__),
        "forward_settlement_cancelled": cancelled_target.cancelled(),
    }


def cancel_pending_count(total=2):
    """Cancel only not-done futures and return the count and their state."""
    done = _settled(1)
    already_cancelled = Future()
    already_cancelled.cancel()
    pending = [Future() for _ in range(total)]
    cancelled_count = mechanics.cancel_pending([done, already_cancelled, *pending])
    return cancelled_count, done.result(), [future.cancelled() for future in pending]


def resolve_containers_structure(values=(1, 2, 3, 4), literal="literal"):
    """Rebuild a nested container shape with the settled future values."""
    first, second, third, fourth = (_settled(value) for value in values)
    return mechanics.resolve_containers(
        {
            "first": first,
            "pair": (second, [third, {"leaf": fourth}]),
            "plain": literal,
        }
    )


def wait_all_ignoring_errors_settles(delay=0.01):
    """Wait for every future while swallowing failures and cancellations."""
    failed_future = Future()
    failed_future.set_exception(ValueError("boom"))
    cancelled_future = Future()
    cancelled_future.cancel()
    late = Future()

    def settle_late():
        time.sleep(delay)
        late.set_result("late")

    worker = threading.Thread(target=settle_late, daemon=True)
    worker.start()
    wait_return = mechanics.wait_all_ignoring_errors([failed_future, cancelled_future, late])
    worker.join(timeout=5)
    return wait_return, late.result(), failed_future.done(), cancelled_future.cancelled()
