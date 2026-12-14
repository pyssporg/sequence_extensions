"""Contract tests for graph-level acceptance claims.

Covers CP-066 point 4 (independent steps overlap and never exceed the bound),
CP-069 and INFO-053 (public post-order and dependency predicate surface, the
wrapped KeyboardInterrupt contract and exception identity, cross-pool
rejection).
"""

import threading
from concurrent.futures import Future

import pytest

from sequence_extensions.graph import (
    GraphFuture,
    GraphPool,
    is_dependency,
    iter_postorder,
    normalise_exception,
    settle_exception,
)

# Shared by per-test in-flight counters; the counter state itself is local to
# each test so no mutable state leaks between tests.
_LOCK = threading.Lock()


def _in_flight_counter():
    """Return per-test counter state plus enter/leave helpers under the lock."""
    state = {"in_flight": 0, "peak": 0}

    def enter():
        with _LOCK:
            state["in_flight"] += 1
            state["peak"] = max(state["peak"], state["in_flight"])

    def leave():
        with _LOCK:
            state["in_flight"] -= 1

    return state, enter, leave


def test_diamond_branches_overlap_within_the_bound():
    """Two ready branches of a diamond run together within max_workers."""
    barrier = threading.Barrier(2, timeout=5)
    state, enter, leave = _in_flight_counter()

    def shared():
        return 1

    def left(x):
        enter()
        try:
            barrier.wait()
            return x + 10
        finally:
            leave()

    def right(x):
        enter()
        try:
            barrier.wait()
            return x + 20
        finally:
            leave()

    def join(a, b):
        return a + b

    with GraphPool(max_workers=2) as pool:
        dep = GraphFuture(shared)
        left_node = GraphFuture(left, dep)
        right_node = GraphFuture(right, dep)
        top = GraphFuture(join, left_node, right_node)
        assert pool.result(top) == 32
    assert state["peak"] == 2


def test_independent_roots_overlap_when_bound_before_read():
    """Two roots bound before either is read run at the same time."""
    barrier = threading.Barrier(2, timeout=5)
    state, enter, leave = _in_flight_counter()

    def root(value):
        enter()
        try:
            barrier.wait()
            return value
        finally:
            leave()

    with GraphPool(max_workers=2) as pool:
        a = GraphFuture(root, 1)
        b = GraphFuture(root, 2)
        pool.bind(a)
        pool.bind(b)
        assert a.result(wait_timeout=5) == 1
        assert b.result(wait_timeout=5) == 2
    assert state["peak"] == 2


def test_concurrency_never_exceeds_max_workers():
    """Six ready roots on two workers overlap but never exceed the bound."""
    barrier = threading.Barrier(2, timeout=5)
    state, enter, leave = _in_flight_counter()

    def root(value):
        enter()
        try:
            barrier.wait()
            return value
        finally:
            leave()

    with GraphPool(max_workers=2) as pool:
        nodes = [GraphFuture(root, i) for i in range(6)]
        for node in nodes:
            pool.bind(node)
        assert [node.result(wait_timeout=5) for node in nodes] == list(range(6))
    assert state["peak"] == 2


def test_iter_postorder_is_deterministic_and_emits_a_diamond_join_once():
    """A diamond walks leaves first and emits the shared join exactly once."""

    def a():
        return 1

    def b(x):
        return x

    def c(x):
        return x

    def d(x, y):
        return x + y

    a_node = GraphFuture(a)
    b_node = GraphFuture(b, a_node)
    c_node = GraphFuture(c, a_node)
    d_node = GraphFuture(d, b_node, c_node)

    def walk():
        return [node.name for node in iter_postorder([d_node], lambda n: n.dependencies)]

    first = walk()
    second = walk()
    assert first == ["a", "b", "c", "d"]
    assert second == first
    assert len(first) == len(set(first)) == 4


def test_iter_postorder_rejects_a_cycle():
    """A DFS back-edge raises ValueError instead of looping forever."""
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda x: x, a)
    a.arguments = {0: b}
    a.dependencies = [b]
    with pytest.raises(ValueError, match="cycle"):
        list(iter_postorder([a], lambda n: n.dependencies))


def test_is_dependency_predicate():
    """GraphFuture and plain Future are dependencies; scalars are not."""
    assert is_dependency(GraphFuture(lambda: 1)) is True
    assert is_dependency(Future()) is True
    assert is_dependency(1) is False
    assert is_dependency(None) is False
    assert is_dependency("x") is False


def test_body_keyboard_interrupt_arrives_wrapped():
    """A body's KeyboardInterrupt cannot hang the future; it arrives wrapped."""

    def stop():
        raise KeyboardInterrupt("stop")

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(stop)
        with pytest.raises(RuntimeError, match="KeyboardInterrupt"):
            pool.result(node)


class Boom(Exception):
    pass


def test_result_reraises_the_same_exception_object():
    """The exception raised by a body is the object re-raised from result."""
    error = Boom("boom")

    def raise_boom():
        raise error

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(raise_boom)
        with pytest.raises(Boom) as caught:
            pool.result(node)
    assert caught.value is error


def test_cross_pool_bind_is_rejected():
    """A node bound to one pool cannot be bound to another; the first pool wins."""
    with GraphPool(max_workers=2) as pool_a:
        node = GraphFuture(lambda: 42)
        pool_a.bind(node)
        with GraphPool(max_workers=2) as pool_b:
            with pytest.raises(ValueError, match="another GraphPool"):
                pool_b.bind(node)
        assert node.result(wait_timeout=5) == 42


def test_normalise_exception_passes_through_an_exception():
    """An ordinary Exception keeps its identity."""
    error = Boom("boom")
    assert normalise_exception(error) is error


def test_normalise_exception_wraps_base_exceptions():
    """SystemExit/KeyboardInterrupt become RuntimeError naming their type."""
    for exc, name in (
        (KeyboardInterrupt("stop"), "KeyboardInterrupt"),
        (SystemExit(3), "SystemExit"),
    ):
        wrapped = normalise_exception(exc)
        assert type(wrapped) is RuntimeError
        assert str(wrapped) == f"{name}: {exc}"


def test_settle_exception_settles_a_pending_future():
    """A pending future is settled with the (normalised) exception."""
    future = Future()
    error = Boom("boom")
    settle_exception(future, error)
    assert future.done() is True
    assert future.exception() is error


def test_settle_exception_is_a_noop_on_a_done_future():
    """A completed future keeps its result; the late exception is dropped."""
    future = Future()
    future.set_result(1)
    settle_exception(future, Boom("later"))
    assert future.result() == 1


def test_settle_exception_swallows_a_cancellation_race():
    """A cancelled future is left cancelled and nothing is raised."""
    future = Future()
    future.cancel()
    settle_exception(future, Boom("late"))
    assert future.cancelled() is True


class _RecordingDispatchPool(GraphPool):
    """Overrides only the dispatch hook; the base does everything else."""

    def __init__(self):
        super().__init__(max_workers=2)
        self.dispatched = []

    def _dispatch(self, node, executor):
        self.dispatched.append((node, executor))
        executor.submit(node._run)


def test_dispatch_hook_receives_ready_node_and_executor():
    """A _dispatch-only subclass sees the node and a live executor."""
    with _RecordingDispatchPool() as pool:
        node = GraphFuture(lambda: 21)
        assert pool.result(node) == 21
    assert [dispatched for dispatched, _ in pool.dispatched] == [node]
    assert pool.dispatched[0][1] is not None


class _RaisingDispatchPool(GraphPool):
    def _dispatch(self, node, executor):
        raise Boom("dispatch failed")


def test_raising_dispatch_settles_the_node_instead_of_propagating():
    """The base _submit_node settles a dispatch failure on the node."""
    with _RaisingDispatchPool(max_workers=2) as pool:
        node = GraphFuture(lambda: 1)
        pool.bind(node)  # must not raise
        assert node.done() is True
        assert isinstance(node.exception(), Boom)
