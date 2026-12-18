"""Semantics split: exact node results versus pool-resolved returned work."""

import concurrent.futures
import threading

import pytest

from sequence_extensions.futures import CycleError, GraphFuture, GraphPool


def test_standalone_run_and_result_return_exact_returned_graph_future():  # CP-093, CP-095
    calls = []
    inner = GraphFuture(lambda: calls.append("inner") or 1)
    node = GraphFuture(lambda: inner)
    assert node.run() is inner
    assert node.result() is inner
    assert node.future.result() is inner
    assert node._returned_future is inner
    assert calls == []
    assert inner.done() is False


def test_standalone_run_and_execute_return_exact_plain_future():  # CP-093, CP-095
    pending = concurrent.futures.Future()
    node = GraphFuture(lambda: pending)
    assert node.run() is pending
    assert node.result() is pending
    assert node.future.result() is pending
    assert pending.done() is False

    other = concurrent.futures.Future()
    second = GraphFuture(lambda: other)
    second.execute()
    assert second.future.result() is other


def test_pool_resolves_returned_graph_future_chain_recursively():  # CP-067
    leaf = GraphFuture(lambda: 9)
    middle = GraphFuture(lambda: leaf)
    outer = GraphFuture(lambda: middle)
    with GraphPool(max_workers=1) as pool:
        assert pool.result(outer, wait_timeout=5) == 9
        assert outer.future.result() is middle
        assert middle.future.result() is leaf
        assert leaf.future.result() == 9


def test_pool_resolves_returned_plain_future_chain_recursively():  # CP-067
    first = concurrent.futures.Future()
    second = concurrent.futures.Future()
    started = threading.Event()

    def body():
        started.set()
        return first

    node = GraphFuture(body)
    with GraphPool(max_workers=1) as pool:
        future = pool.submit(node)
        assert started.wait(5)
        assert node.future.result(timeout=2) is first
        first.set_result(second)
        second.set_result(13)
        assert future.result(timeout=5) == 13


def test_pool_resolves_plain_dependency_chain_to_final_value():  # CP-067
    outer = concurrent.futures.Future()
    inner = concurrent.futures.Future()
    node = GraphFuture(lambda value: value * 2, outer)
    with GraphPool(max_workers=1) as pool:
        future = pool.submit(node)
        outer.set_result(inner)
        inner.set_result(21)
        assert future.result(timeout=5) == 42


def test_pool_resolves_plain_dependency_that_yields_graph_future():  # CP-067
    leaf = GraphFuture(lambda: 6)
    plain = concurrent.futures.Future()
    node = GraphFuture(lambda value: value + 1, plain)
    with GraphPool(max_workers=1) as pool:
        future = pool.submit(node)
        plain.set_result(leaf)
        assert future.result(timeout=5) == 7


def test_pool_substitutes_resolved_returned_values_into_dependents():  # CP-067
    leaf = GraphFuture(lambda: 9)
    middle = GraphFuture(lambda: leaf)
    dep = GraphFuture(lambda: middle)
    consumer = GraphFuture(lambda value: value * 2, dep)
    with GraphPool(max_workers=2) as pool:
        assert pool.result(consumer, wait_timeout=5) == 18
        assert dep.future.result() is middle
        assert middle.future.result() is leaf


def test_pool_substitutes_resolved_plain_returned_value_into_dependent():  # CP-067
    pending = concurrent.futures.Future()
    started = threading.Event()

    def dep_body():
        started.set()
        return pending

    dep = GraphFuture(dep_body)
    consumer = GraphFuture(lambda value: value + 1, dep)
    with GraphPool(max_workers=1) as pool:
        future = pool.submit(consumer)
        assert started.wait(5)
        pending.set_result(41)
        assert future.result(timeout=5) == 42


def test_pending_returned_plain_future_does_not_occupy_worker():  # CP-067
    pending = concurrent.futures.Future()
    started = threading.Event()

    def returns_pending():
        started.set()
        return pending

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(returns_pending)
        future = pool.submit(node)
        assert started.wait(5)
        assert node.future.result(timeout=2) is pending
        assert pool.result(GraphFuture(lambda: 5), wait_timeout=2) == 5
        pending.set_result(7)
        assert future.result(timeout=2) == 7


def test_returned_future_failure_surfaces_with_identity_and_cancels_dependent():  # CP-067, CP-076
    error = ValueError("inner failure")
    returned = []

    def inner_body():
        raise error

    def dep_body():
        inner = GraphFuture(inner_body)
        returned.append(inner)
        return inner

    dep = GraphFuture(dep_body)
    consumer = GraphFuture(lambda value: value, dep)
    with GraphPool(max_workers=2) as pool:
        with pytest.raises(ValueError) as caught:
            pool.result(dep, wait_timeout=5)
        assert caught.value is error
        assert dep.future.result() is returned[0]
        assert dep.succeeded() is True

        with pytest.raises(concurrent.futures.CancelledError):
            pool.result(consumer, wait_timeout=5)
        assert consumer.cancelled() is True
        assert consumer.cancellation_cause() is error


def test_returned_plain_future_cancellation_reaches_pool_result():  # CP-067
    pending = concurrent.futures.Future()
    started = threading.Event()

    def body():
        started.set()
        return pending

    node = GraphFuture(body)
    with GraphPool(max_workers=1) as pool:
        future = pool.submit(node)
        assert started.wait(5)
        assert node.future.result(timeout=2) is pending
        assert pending.cancel() is True
        with pytest.raises(concurrent.futures.CancelledError):
            future.result(timeout=5)


def test_returned_self_cycle_fails_visibly_without_losing_raw_result():  # CP-067, CP-095
    outer = None

    def returns_outer():
        return outer

    outer = GraphFuture(returns_outer)
    with GraphPool(max_workers=2) as pool:
        with pytest.raises(CycleError, match="cycle"):
            pool.result(outer, wait_timeout=5)
        assert outer.future.result() is outer


def test_mutual_returned_cycle_fails_visibly():  # CP-067, CP-095
    holder = {}

    def returns_b():
        return holder["b"]

    a = GraphFuture(returns_b).set_name("a")

    def returns_a():
        return holder["a"]

    b = GraphFuture(returns_a).set_name("b")
    holder["a"] = a
    holder["b"] = b
    with GraphPool(max_workers=2) as pool:
        with pytest.raises(CycleError, match="cycle"):
            pool.result(a, wait_timeout=5)
        assert a.future.result() is b
        assert b.future.result() is a


def test_submit_returns_resolved_future_distinct_from_raw_when_chaining():  # CP-067, CP-095
    inner = GraphFuture(lambda: 11)
    outer = GraphFuture(lambda: inner)
    with GraphPool(max_workers=1) as pool:
        future = pool.submit(outer)
        assert isinstance(future, concurrent.futures.Future)
        assert future is not outer.future
        assert future.result(timeout=5) == 11
        assert outer.future.result() is inner
        assert outer.result() is inner


def test_pool_exit_cancels_pending_resolved_returned_future():  # CP-067, CP-097
    pending = concurrent.futures.Future()
    started = threading.Event()

    def body():
        started.set()
        return pending

    pool = GraphPool(max_workers=1)
    node = GraphFuture(body)
    future = pool.submit(node)
    assert started.wait(5)
    assert node.future.result(timeout=2) is pending
    pool.__exit__(None, None, None)
    assert future.cancelled() is True
    assert pending.cancelled() is False
