"""Tests for the generic future mechanics module (IMP-042 part 3).

One real test per helper: the timeout tri-state, value and exception
settlement, forwarding with the cancellation race, pending cancellation,
nested-shape resolution (containers, resolver hook, trace types), and the
wait-for-all drain.
"""

import pickle
import threading
import time
from collections import namedtuple
from concurrent.futures import Future, InvalidStateError
from types import MappingProxyType

import pytest

from sequence_extensions.futures import mechanics
from sequence_extensions.futures._internal.settlement import settle_exception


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
# forward_settlement
# ---------------------------------------------------------------- #
def test_forward_settlement_forwards_a_result_and_returns_the_target():
    source = Future()
    target = Future()
    assert mechanics.forward_settlement(source, target) is target

    source.set_result(7)

    assert target.result() == 7


def test_forward_settlement_forwards_an_exception():
    source = Future()
    target = Future()
    mechanics.forward_settlement(source, target)
    error = ValueError("boom")

    source.set_exception(error)

    assert target.exception() is error


def test_forward_settlement_normalises_a_base_exception():
    source = Future()
    target = Future()
    mechanics.forward_settlement(source, target)

    source.set_exception(KeyboardInterrupt("stop"))

    with pytest.raises(RuntimeError, match="KeyboardInterrupt"):
        target.result()


def test_forward_settlement_forwards_a_cancelled_source():
    source = Future()
    target = Future()
    mechanics.forward_settlement(source, target)

    source.cancel()

    assert target.cancelled() is True


def test_forward_settlement_forwards_an_already_settled_source():
    source = Future()
    source.set_result(3)
    target = Future()

    mechanics.forward_settlement(source, target)

    assert target.result() == 3


def test_forward_settlement_keeps_the_target_result_when_it_settles_first():
    source = Future()
    target = Future()
    mechanics.forward_settlement(source, target)
    target.set_result("first")

    source.set_result("second")

    assert target.result() == "first"


def test_forward_settlement_swallows_the_cancellation_race():
    source = Future()
    target = Future()
    mechanics.forward_settlement(source, target)

    target.cancel()
    source.set_result("late")

    assert target.cancelled() is True


# ---------------------------------------------------------------- #
# settle_result
# ---------------------------------------------------------------- #
def test_settle_result_sets_a_fresh_future_once():
    future = Future()

    assert mechanics.settle_result(future, 5) is True
    assert future.result() == 5
    # The second settlement is refused, not raised.
    assert mechanics.settle_result(future, 6) is False
    assert future.result() == 5


def test_settle_result_leaves_a_done_future_and_reports_false():
    future = Future()
    future.set_result("first")

    assert mechanics.settle_result(future, "second") is False
    assert future.result() == "first"


def test_settle_result_leaves_a_cancelled_future_and_reports_false():
    future = Future()
    future.cancel()

    assert mechanics.settle_result(future, 1) is False
    assert future.cancelled() is True


class _RacingResult:
    """A future that reports pending, then loses the settlement race."""

    def done(self):
        return False

    def set_result(self, value):
        raise InvalidStateError("settled after the done check")


def test_settle_result_swallows_the_cancellation_race():
    assert mechanics.settle_result(_RacingResult(), "late") is False


def test_settle_result_composes_with_the_exception_side():
    future = Future()
    settle_exception(future, ValueError("boom"))

    assert mechanics.settle_result(future, "ignored") is False
    assert isinstance(future.exception(), ValueError)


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
# resolve_containers
# ---------------------------------------------------------------- #
def _settled(value):
    future = Future()
    future.set_result(value)
    return future


def test_resolve_containers_rebuilds_a_nested_shape_in_order():
    structure = {
        "first": _settled(1),
        "pair": (_settled(2), [_settled(3), {"leaf": _settled(4)}]),
        "plain": "literal",
    }

    collected = mechanics.resolve_containers(structure)

    assert collected == {"first": 1, "pair": (2, [3, {"leaf": 4}]), "plain": "literal"}
    assert isinstance(collected["pair"], tuple)
    assert isinstance(collected["pair"][1], list)


def test_resolve_containers_passes_non_future_leaves_through():
    marker = object()
    assert mechanics.resolve_containers(marker) is marker
    assert mechanics.resolve_containers([1, ("a", None)]) == [1, ("a", None)]


def test_resolve_containers_propagates_a_future_exception():
    failed = Future()
    failed.set_exception(ValueError("boom"))

    with pytest.raises(ValueError, match="boom"):
        mechanics.resolve_containers({"nested": [failed]})


def test_resolve_containers_default_resolver_keeps_a_plain_leaf_identity():
    marker = object()

    collected = mechanics.resolve_containers({"future": _settled(1), "value": marker})

    assert collected["future"] == 1
    assert collected["value"] is marker


def test_resolve_containers_walks_a_non_dict_mapping_into_a_plain_dict():
    proxy = MappingProxyType({"first": _settled(1), "nested": [_settled(2)]})

    collected = mechanics.resolve_containers(proxy)

    assert collected == {"first": 1, "nested": [2]}
    assert type(collected) is dict


def test_resolve_containers_rebuilds_a_namedtuple_as_its_own_type():
    pair = namedtuple("pair", "left right")

    collected = mechanics.resolve_containers(pair(_settled(1), pair(_settled(2), _settled(3))))

    assert isinstance(collected, pair)
    assert collected == (1, (2, 3))


def test_resolve_containers_keeps_an_orderable_tuple_subclass():
    class Items(tuple):
        def __new__(cls, items):
            return super().__new__(cls, items)

    collected = mechanics.resolve_containers(Items([_settled(1), _settled(2)]))

    assert isinstance(collected, Items)
    assert tuple(collected) == (1, 2)


def test_resolve_containers_falls_back_to_a_plain_tuple_when_the_subclass_rejects_a_sequence():
    class TwoPart(tuple):
        def __new__(cls, left, right):
            return super().__new__(cls, (left, right))

    collected = mechanics.resolve_containers(TwoPart(_settled(1), _settled(2)))

    assert type(collected) is tuple
    assert collected == (1, 2)


def test_resolve_containers_rebuilds_sets_and_frozensets_with_their_type():
    collected = mechanics.resolve_containers({_settled(1), _settled(2)})
    frozen = mechanics.resolve_containers(frozenset({_settled(3)}))

    assert collected == {1, 2}
    assert type(collected) is set
    assert frozen == frozenset({3})
    assert type(frozen) is frozenset


def test_resolve_containers_calls_a_given_resolver_once_per_leaf_and_never_on_a_key():
    calls = []

    def double(value):
        calls.append(value)
        return value * 2

    collected = mechanics.resolve_containers({"key": [1, (2, 3)], "other": 4}, resolve=double)

    assert collected == {"key": [2, (4, 6)], "other": 8}
    assert calls == [1, 2, 3, 4]


def test_a_given_resolver_replaces_the_default_future_hook():
    future = _settled(1)

    assert mechanics.resolve_containers(future, resolve=lambda value: "leaf") == "leaf"


def test_resolve_containers_resolves_every_set_member_though_order_is_unspecified():
    seen = []

    def record(value):
        seen.append(value)
        return -value

    collected = mechanics.resolve_containers(frozenset({1, 2, 3}), resolve=record)

    assert collected == frozenset({-1, -2, -3})
    assert sorted(seen) == [1, 2, 3]


def test_resolve_containers_propagates_a_resolver_exception():
    def boom(_value):
        raise ValueError("resolve failed")

    with pytest.raises(ValueError, match="resolve failed"):
        mechanics.resolve_containers({"nested": [1]}, resolve=boom)


# ---------------------------------------------------------------- #
# wait_all_ignoring_errors
# ---------------------------------------------------------------- #
def test_wait_all_ignoring_errors_waits_for_every_future_and_swallows_failures():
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
    assert mechanics.wait_all_ignoring_errors([failed, cancelled, late]) is None
    assert late.result() == "late"
    worker.join(timeout=5)


# ---------------------------------------------------------------- #
# errors_as_values
# ---------------------------------------------------------------- #
def test_errors_as_values_converts_an_exception_to_an_error_value():
    def boom(value):
        raise ValueError(f"bad {value}")

    wrapped = mechanics.errors_as_values(boom)

    value = wrapped(7)

    assert isinstance(value, mechanics.ErrorValue)
    assert value == mechanics.ErrorValue(type="ValueError", message="bad 7")
    assert pickle.loads(pickle.dumps(value)) == value


def test_errors_as_values_returns_the_callable_result_when_it_succeeds():
    wrapped = mechanics.errors_as_values(lambda x: x * 2)
    assert wrapped(21) == 42


def test_errors_as_values_uses_on_error_when_given():
    wrapped = mechanics.errors_as_values(
        lambda: (_ for _ in ()).throw(RuntimeError("boom")),
        on_error=lambda exc: f"caught {type(exc).__name__}: {exc}",
    )
    assert wrapped() == "caught RuntimeError: boom"


def test_errors_as_values_lets_base_exceptions_propagate():
    def stop():
        raise KeyboardInterrupt("stop")

    wrapped = mechanics.errors_as_values(stop)

    with pytest.raises(KeyboardInterrupt, match="stop"):
        wrapped()


def test_errors_as_values_is_exported_only_from_mechanics():
    assert "errors_as_values" in mechanics.__all__
    assert "ErrorValue" in mechanics.__all__
    import sequence_extensions.futures as futures_package
    import sequence_extensions.futures.graph_future as facade

    assert "errors_as_values" not in facade.__all__
    assert "ErrorValue" not in facade.__all__
    assert "errors_as_values" not in futures_package.__all__
    assert "ErrorValue" not in futures_package.__all__
    assert len(facade.__all__) == 11


# ---------------------------------------------------------------- #
# settlement rule reuse
# ---------------------------------------------------------------- #
def test_mechanics_reuses_the_shared_settlement_rule_without_re_exporting_it():
    assert mechanics.settlement.settle_exception is settle_exception
    assert not hasattr(mechanics, "settle_exception")
