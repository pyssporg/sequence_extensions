"""Tests for the generic future mechanics module (IMP-042 part 3).

One real test per helper: the timeout tri-state, chaining with the
cancellation race, pending cancellation, nested-shape collection, and the
wait-for-all drain.
"""

import threading
import time
from concurrent.futures import Future, InvalidStateError

import pytest

from sequence_extensions.futures import mechanics
from sequence_extensions.futures._settlement import settle_exception


# ---------------------------------------------------------------- #
# run_with_timeout
# ---------------------------------------------------------------- #
def test_run_with_timeout_returns_the_value():
    outcome = mechanics.run_with_timeout(lambda: 21 * 2, 5)
    assert outcome.value == 42
    assert outcome.error is None
    assert outcome.timed_out is False
    assert outcome.succeeded is True
    assert outcome.failed is False
    assert outcome.state == "ok"


def test_run_with_timeout_reports_the_error_without_raising():
    def boom():
        raise ValueError("boom")

    outcome = mechanics.run_with_timeout(boom, 5)
    assert isinstance(outcome.error, ValueError)
    assert str(outcome.error) == "boom"
    assert outcome.value is None
    assert outcome.timed_out is False
    assert outcome.failed is True
    assert outcome.succeeded is False
    assert outcome.state == "error"


@pytest.mark.flaky_timing
def test_run_with_timeout_reports_a_timeout_and_keeps_the_thread_running():
    finished = threading.Event()

    def slow():
        time.sleep(0.3)
        finished.set()
        return "late"

    outcome = mechanics.run_with_timeout(slow, 0.05)
    assert outcome.timed_out is True
    assert outcome.state == "timed_out"
    assert outcome.succeeded is False
    assert outcome.failed is False
    assert outcome.value is None
    assert outcome.error is None
    # The thread is not preempted: it still lands its side effect.
    assert finished.wait(timeout=5) is True


def test_run_with_timeout_uses_a_daemon_thread_with_the_given_name():
    seen = {}

    def body():
        thread = threading.current_thread()
        seen["name"] = thread.name
        seen["daemon"] = thread.daemon
        return 1

    assert mechanics.run_with_timeout(body, 5, thread_name="probe").value == 1
    assert seen == {"name": "probe", "daemon": True}


# ---------------------------------------------------------------- #
# chain
# ---------------------------------------------------------------- #
def test_chain_forwards_a_result_and_returns_the_target():
    source = Future()
    target = Future()
    assert mechanics.chain(source, target) is target

    source.set_result(7)

    assert target.result() == 7


def test_chain_forwards_an_exception():
    source = Future()
    target = Future()
    mechanics.chain(source, target)
    error = ValueError("boom")

    source.set_exception(error)

    assert target.exception() is error


def test_chain_normalises_a_base_exception():
    source = Future()
    target = Future()
    mechanics.chain(source, target)

    source.set_exception(KeyboardInterrupt("stop"))

    with pytest.raises(RuntimeError, match="KeyboardInterrupt"):
        target.result()


def test_chain_forwards_a_cancelled_source():
    source = Future()
    target = Future()
    mechanics.chain(source, target)

    source.cancel()

    assert target.cancelled() is True


def test_chain_forwards_an_already_settled_source():
    source = Future()
    source.set_result(3)
    target = Future()

    mechanics.chain(source, target)

    assert target.result() == 3


def test_chain_keeps_the_target_result_when_it_settles_first():
    source = Future()
    target = Future()
    mechanics.chain(source, target)
    target.set_result("first")

    source.set_result("second")

    assert target.result() == "first"


def test_chain_swallows_the_cancellation_race():
    source = Future()
    target = Future()
    mechanics.chain(source, target)

    target.cancel()
    source.set_result("late")

    assert target.cancelled() is True


# ---------------------------------------------------------------- #
# cancel_pending
# ---------------------------------------------------------------- #
def test_cancel_pending_cancels_only_pending_futures_and_counts_them():
    done = Future()
    done.set_result(1)
    already_cancelled = Future()
    already_cancelled.cancel()
    pending = [Future(), Future()]

    cancelled = mechanics.cancel_pending([done, already_cancelled, *pending])

    assert cancelled == 2
    assert done.result() == 1
    assert already_cancelled.cancelled() is True
    assert [future.cancelled() for future in pending] == [True, True]


class _RacingCancel:
    """A future that reports pending, then loses the cancellation race."""

    def done(self):
        return False

    def cancel(self):
        raise InvalidStateError("settled after the done check")


def test_cancel_pending_swallows_the_race():
    assert mechanics.cancel_pending([_RacingCancel()]) == 0


# ---------------------------------------------------------------- #
# collect
# ---------------------------------------------------------------- #
def _settled(value):
    future = Future()
    future.set_result(value)
    return future


def test_collect_rebuilds_a_nested_shape_in_order():
    structure = {
        "first": _settled(1),
        "pair": (_settled(2), [_settled(3), {"leaf": _settled(4)}]),
        "plain": "literal",
    }

    collected = mechanics.collect(structure)

    assert collected == {"first": 1, "pair": (2, [3, {"leaf": 4}]), "plain": "literal"}
    assert isinstance(collected["pair"], tuple)
    assert isinstance(collected["pair"][1], list)


def test_collect_passes_non_future_leaves_through():
    marker = object()
    assert mechanics.collect(marker) is marker
    assert mechanics.collect([1, ("a", None)]) == [1, ("a", None)]


def test_collect_propagates_a_future_exception():
    failed = Future()
    failed.set_exception(ValueError("boom"))

    with pytest.raises(ValueError, match="boom"):
        mechanics.collect({"nested": [failed]})


# ---------------------------------------------------------------- #
# wait_all
# ---------------------------------------------------------------- #
def test_wait_all_waits_for_every_future_and_swallows_failures():
    failed = Future()
    failed.set_exception(ValueError("boom"))
    cancelled = Future()
    cancelled.cancel()
    gate = threading.Event()
    late = Future()

    def settle_late():
        gate.wait(timeout=5)
        late.set_result("late")

    worker = threading.Thread(target=settle_late, daemon=True)
    worker.start()
    gate.set()
    assert mechanics.wait_all([failed, cancelled, late]) is None
    assert late.result() == "late"
    worker.join(timeout=5)


# ---------------------------------------------------------------- #
# settlement rule reuse
# ---------------------------------------------------------------- #
def test_mechanics_reuses_the_shared_settlement_rule_without_re_exporting_it():
    assert mechanics._settlement.settle_exception is settle_exception
    assert not hasattr(mechanics, "settle_exception")
