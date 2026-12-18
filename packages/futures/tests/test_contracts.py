"""Contract tests for graph-level acceptance claims.

Covers CP-066 point 4 (independent steps overlap and never exceed the bound),
and INFO-053 (public post-order and dependency predicate surface, the
wrapped KeyboardInterrupt contract and exception identity, cross-pool
rejection).
"""

import threading
from concurrent.futures import Future, InvalidStateError

import pytest

import sequence_extensions.futures as graph_package
from sequence_extensions.futures import (
    CycleError,
    GraphFuture,
    GraphPool,
)
from sequence_extensions.futures.mechanics import normalise_exception, settle_exception

iter_postorder = GraphFuture.iter_postorder
dependency_graph = GraphFuture.dependency_graph
is_dependency = GraphFuture.is_dependency

_PUBLIC_SURFACE = [
    "AttemptPolicy",
    "CycleError",
    "Edge",
    "GraphFuture",
    "GraphPool",
    "GraphShape",
    "snapshot",
]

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


def test_diamond_branches_overlap_within_the_bound():  # CP-066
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


def test_independent_roots_overlap_when_bound_before_read():  # CP-066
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
        pool.submit(a)
        pool.submit(b)
        assert a.result(wait_timeout=5) == 1
        assert b.result(wait_timeout=5) == 2
    assert state["peak"] == 2


def test_concurrency_never_exceeds_max_workers():  # CP-066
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
            pool.submit(node)
        assert [node.result(wait_timeout=5) for node in nodes] == list(range(6))
    assert state["peak"] == 2


def test_iter_postorder_is_deterministic_and_emits_a_diamond_join_once():  # CP-102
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


def test_iter_postorder_rejects_a_cycle():  # CP-102
    """A DFS back-edge raises ValueError instead of looping forever."""
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda x: x, a)
    a.arguments = {0: b}
    a.dependencies = [b]
    with pytest.raises(ValueError, match="cycle"):
        list(iter_postorder([a], lambda n: n.dependencies))


def test_iter_postorder_honours_a_shared_visiting_set():  # CP-102
    """A node already in progress in the caller's set is a back-edge."""
    node = GraphFuture(lambda: 1)
    with pytest.raises(CycleError, match="dependency cycle detected"):
        list(iter_postorder([node], lambda n: n.dependencies, visiting={id(node)}))


def test_dependency_graph_maps_declared_edges_leaves_first():  # CP-088
    """A diamond extracts into deterministic adjacency, the join emitted once."""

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

    graph = dependency_graph(d_node)
    assert list(graph) == [a_node, b_node, c_node, d_node]
    assert graph[a_node] == ()
    assert graph[b_node] == (a_node,)
    assert graph[c_node] == (a_node,)
    assert graph[d_node] == (b_node, c_node)
    assert dependency_graph([d_node]) == graph
    assert dependency_graph([b_node, d_node]) == graph


def test_dependency_graph_omits_plain_futures():  # CP-088
    """A plain Future is awaited but is not a node in the extracted graph."""
    external = Future()
    node = GraphFuture(lambda x: x, external)

    graph = dependency_graph(node)

    assert list(graph) == [node]
    assert graph[node] == ()


def test_dependency_graph_rejects_a_cycle():  # CP-088
    """A cyclic declared graph raises instead of looping forever."""
    first = GraphFuture(lambda: 1)
    second = GraphFuture(lambda x: x, first)
    first.arguments = {0: second}
    first.dependencies = [second]

    with pytest.raises(ValueError, match="cycle"):
        dependency_graph(second)


def test_validate_accepts_acyclic_declared_graphs():  # CP-098
    """A diamond validates from a single root or an iterable of roots."""
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda x: x, a)
    c = GraphFuture(lambda x, y: x + y, a, b)
    assert GraphFuture.validate(c) is None
    assert GraphFuture.validate([c]) is None
    assert GraphFuture.validate([b, c]) is None


def test_validate_rejects_a_declared_cycle():  # CP-098
    """A cyclic declared graph raises the existing CycleError."""
    first = GraphFuture(lambda: 1)
    second = GraphFuture(lambda x: x, first)
    first.arguments = {0: second}
    first.dependencies = [second]
    with pytest.raises(CycleError, match="dependency cycle detected"):
        GraphFuture.validate(second)
    with pytest.raises(CycleError, match="dependency cycle detected"):
        GraphFuture.validate([second])


def test_validate_omits_plain_futures():  # CP-098
    """A plain Future is awaited by evaluation but is not a graph node."""
    external = Future()
    node = GraphFuture(lambda x: x, external)
    assert GraphFuture.validate(node) is None


def test_validate_does_not_execute_schedule_or_mutate_nodes():  # CP-098
    """Validation walks declared edges only and leaves node state untouched."""
    calls = []

    def leaf():
        calls.append("leaf")
        return 1

    def root(value):
        calls.append("root")
        return value

    leaf_node = GraphFuture(leaf)
    root_node = GraphFuture(root, leaf_node)
    sibling = GraphFuture(lambda value: value, leaf_node)
    nodes = (leaf_node, root_node, sibling)

    def snapshot(node):
        return (
            id(node.future),
            node._epoch,
            node._queued,
            node._started,
            node._evaluation_requested,
            node._evaluated_revision,
            node._evaluated_dependencies,
            node.future.done(),
            tuple(node.dependencies),
            dict(node.arguments),
        )

    before = [snapshot(node) for node in nodes]
    assert GraphFuture.validate(root_node) is None
    assert [snapshot(node) for node in nodes] == before
    assert calls == []


def test_validate_uses_a_caller_dependencies_callable():  # CP-098
    """A custom callable lets validation walk arbitrary node objects."""
    class Node:
        def __init__(self, name):
            self.name = name
            self.dependencies = []

    a = Node("a")
    b = Node("b")
    c = Node("c")
    b.dependencies = [a]
    c.dependencies = [b]
    assert GraphFuture.validate([c], lambda node: node.dependencies) is None
    assert GraphFuture.validate(c, lambda node: node.dependencies) is None
    a.dependencies = [c]
    with pytest.raises(CycleError, match="dependency cycle detected"):
        GraphFuture.validate([c], lambda node: node.dependencies)
    with pytest.raises(CycleError, match="dependency cycle detected"):
        GraphFuture.validate(c, lambda node: node.dependencies)


def test_is_dependency_predicate():  # CP-094
    """GraphFuture and plain Future are dependencies; scalars are not."""
    assert is_dependency(GraphFuture(lambda: 1)) is True
    assert is_dependency(Future()) is True
    assert is_dependency(1) is False
    assert is_dependency(None) is False
    assert is_dependency("x") is False


def test_body_keyboard_interrupt_arrives_wrapped():  # CP-076
    """A body's KeyboardInterrupt cannot hang the future; it arrives wrapped."""

    def stop():
        raise KeyboardInterrupt("stop")

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(stop)
        with pytest.raises(RuntimeError, match="KeyboardInterrupt"):
            pool.result(node)


class Boom(Exception):
    pass


def test_result_reraises_the_same_exception_object():  # CP-076
    """The exception raised by a body is the object re-raised from result."""
    error = Boom("boom")

    def raise_boom():
        raise error

    with GraphPool(max_workers=2) as pool:
        node = GraphFuture(raise_boom)
        with pytest.raises(Boom) as caught:
            pool.result(node)
    assert caught.value is error


def test_two_pools_submit_the_same_graph_without_error_or_double_run():  # CP-066
    """Two pools may evaluate the same graph; submits join single-flight."""
    calls = []

    def body():
        calls.append(1)
        return 42

    node = GraphFuture(body)
    with GraphPool(max_workers=1) as pool_a:
        future_a = pool_a.submit(node)
        with GraphPool(max_workers=1) as pool_b:
            future_b = pool_b.submit(node)
            assert future_a is future_b
            assert pool_b.result(node) == 42
        assert pool_a.result(node) == 42
    assert calls == [1]


def test_normalise_exception_returns_an_ordinary_exception_unchanged():
    """An ordinary Exception is already safe to carry; identity is preserved."""
    error = Boom("boom")
    assert normalise_exception(error) is error


def test_normalise_exception_wraps_a_base_exception():
    """A BaseException becomes a RuntimeError naming the original type."""
    wrapped = normalise_exception(KeyboardInterrupt("stop"))
    assert isinstance(wrapped, RuntimeError)
    assert "KeyboardInterrupt" in str(wrapped)


def test_settle_exception_settles_a_pending_future():
    """A pending Future is settled with the normalised exception."""
    future = Future()
    error = Boom("boom")
    settle_exception(future, error)
    assert future.done() is True
    assert future.exception() is error


def test_settle_exception_is_a_noop_on_a_done_future():
    """A completed Future keeps its result; the late exception is dropped."""
    future = Future()
    future.set_result(1)
    settle_exception(future, Boom("later"))
    assert future.result() == 1


def test_settle_exception_swallows_a_cancellation_race():
    """A cancelled Future is left cancelled and nothing is raised."""
    future = Future()
    future.cancel()
    settle_exception(future, Boom("late"))
    assert future.cancelled() is True


def test_graph_future_settle_exception_wraps_a_base_exception():
    """A BaseException never escapes as a BaseException; it arrives wrapped."""
    node = GraphFuture(lambda: 1)
    node.settle_exception(KeyboardInterrupt("stop"))
    with pytest.raises(RuntimeError, match="KeyboardInterrupt"):
        node.result()


def test_graph_future_settle_exception_settles_a_pending_future():
    """A pending future is settled with the (normalised) exception."""
    node = GraphFuture(lambda: 1)
    error = Boom("boom")
    node.settle_exception(error)
    assert node.done() is True
    assert node.exception() is error


def test_graph_future_settle_exception_is_a_noop_on_a_done_future():
    """A completed future keeps its result; the late exception is dropped."""
    node = GraphFuture(lambda: 1)
    node.future.set_result(1)
    node.settle_exception(Boom("later"))
    assert node.result() == 1


def test_graph_future_settle_exception_swallows_a_cancellation_race():
    """A cancelled future is left cancelled and nothing is raised."""
    node = GraphFuture(lambda: 1)
    node.future.cancel()
    node.settle_exception(Boom("late"))
    assert node.cancelled() is True


class _RacingFuture:
    """A future that reports pending, then loses the settlement race."""

    def done(self):
        return False

    def set_exception(self, exc):
        raise InvalidStateError("cancelled after the done check")


class _RacingResultFuture:
    """A future that reports pending, then loses the result settlement race."""

    def done(self):
        return False

    def set_result(self, value):
        raise InvalidStateError("cancelled after the done check")


def test_graph_future_settle_exception_swallows_a_race_after_the_done_check():
    """The InvalidStateError branch is reached when done() and settle race."""
    node = GraphFuture(lambda: 1)
    node.future = _RacingFuture()
    node.settle_exception(Boom("late"))


def test_graph_future_settle_exception_ignores_a_stale_epoch():
    """A stale completion does not settle the current evaluation's future."""
    node = GraphFuture(lambda: 1)
    node.settle_exception(Boom("stale"), epoch=node._epoch - 1)
    assert node.done() is False
    error = Boom("fresh")
    node.settle_exception(error, epoch=node._epoch)
    assert node.exception() is error


def test_settle_exception_swallows_a_race_after_the_done_check():
    """The InvalidStateError branch is reached when done() and settle race."""
    settle_exception(_RacingFuture(), Boom("late"))


def test_graph_future_settle_result_sets_a_value_once():
    """A pending GraphFuture is settled with a value exactly once."""
    node = GraphFuture(lambda: 1)
    assert node.settle_result(5) is True
    assert node.settle_result(6) is False
    assert node.result() == 5


def test_graph_future_settle_result_leaves_done_and_cancelled_futures():
    """A done or cancelled future keeps its outcome and reports False."""
    done = GraphFuture(lambda: 1)
    done.future.set_result("first")
    assert done.settle_result("second") is False
    assert done.result() == "first"

    cancelled = GraphFuture(lambda: 1)
    cancelled.future.cancel()
    assert cancelled.settle_result("late") is False
    assert cancelled.cancelled() is True


def test_graph_future_settle_result_does_not_normalise_the_value():
    """A value is stored as given, unlike an exception."""
    node = GraphFuture(lambda: 1)
    value = KeyboardInterrupt("payload")
    assert node.settle_result(value) is True
    assert node.future.result() is value


def test_graph_future_settle_result_ignores_a_stale_epoch():
    """A stale completion does not settle the current evaluation's future."""
    node = GraphFuture(lambda: 1)
    assert node.settle_result("stale", epoch=node._epoch - 1) is False
    assert node.done() is False
    assert node.settle_result("fresh", epoch=node._epoch) is True
    assert node.result() == "fresh"


def test_graph_future_settle_result_swallows_a_race_after_the_done_check():
    """The InvalidStateError branch is reached when done() and settle race."""
    node = GraphFuture(lambda: 1)
    node.future = _RacingResultFuture()
    assert node.settle_result("late") is False


def test_graph_future_execute_guards_epoch_and_runs_once():  # CP-093
    """The public execute seam honours the epoch guard and settles once."""
    calls = []
    node = GraphFuture(lambda: calls.append("ran") or 5)
    node.execute(epoch=node._epoch + 1)
    assert node.done() is False
    node.execute(epoch=node._epoch)
    assert node.result() == 5
    node.execute(epoch=node._epoch)
    assert calls == ["ran"]


def test_graph_future_execute_does_not_invoke_guard():  # CP-093
    """Guard stays with run()/result(); execute runs the body directly."""
    guard_calls = []
    calls = []

    def guard(node):
        guard_calls.append(node)
        raise RuntimeError("guard must not run")

    node = GraphFuture(lambda: calls.append("body") or 7, guard=guard)
    node.execute()
    assert node.future.result() == 7
    assert calls == ["body"]
    assert guard_calls == []


def test_graph_future_execute_leaves_fresh_reset_to_run():  # CP-093
    """execute() does not reset the current evaluation; run() starts a fresh one."""
    calls = []
    node = GraphFuture(lambda x: calls.append(x) or x, 1)
    assert node.run() == 1
    node.override_arguments(2)
    node.execute()
    assert node.result() == 1
    assert calls == [1]
    assert node.run() == 2
    assert calls == [1, 2]


def test_graph_future_carries_the_staticmethod_aliases():  # CP-094, CP-098, CP-088, CP-102
    """The four graph helpers are also static-method aliases on GraphFuture."""
    assert isinstance(GraphFuture.__dict__["is_dependency"], staticmethod)
    assert isinstance(GraphFuture.__dict__["iter_postorder"], staticmethod)
    assert isinstance(GraphFuture.__dict__["dependency_graph"], staticmethod)
    assert isinstance(GraphFuture.__dict__["validate"], staticmethod)

    class LocalSubclass(GraphFuture):
        pass

    assert LocalSubclass.is_dependency is GraphFuture.is_dependency
    assert LocalSubclass.iter_postorder is GraphFuture.iter_postorder
    assert LocalSubclass.dependency_graph is GraphFuture.dependency_graph
    assert LocalSubclass.validate is GraphFuture.validate


def test_public_surface_is_exactly_seven_names():
    """The package root exposes the seven public names, in order."""
    assert graph_package.__all__ == _PUBLIC_SURFACE


def test_module_paths_export_their_one_object():
    """node, policy, and pool are module paths, each exporting its object."""
    import sequence_extensions.futures.node as node_module
    import sequence_extensions.futures.policy as policy_module
    import sequence_extensions.futures.pool as pool_module

    assert node_module.__all__ == ["GraphFuture"]
    assert node_module.GraphFuture is GraphFuture
    assert policy_module.__all__ == ["AttemptPolicy"]
    assert policy_module.AttemptPolicy is graph_package.AttemptPolicy
    assert pool_module.__all__ == ["GraphPool"]
    assert pool_module.GraphPool is GraphPool


class _RecordingDispatchPool(GraphPool):
    """Overrides only the dispatch hook; the base does everything else."""

    def __init__(self):
        super().__init__(max_workers=2)
        self.dispatched = []

    def submit_to_executor(self, node, executor):
        self.dispatched.append((node, executor))
        executor.submit(node.execute, node._epoch)


def test_submit_to_executor_hook_receives_ready_node_and_executor():
    """A submit_to_executor-only subclass sees the node and a live executor."""
    with _RecordingDispatchPool() as pool:
        node = GraphFuture(lambda: 21)
        assert pool.result(node) == 21
    assert [dispatched for dispatched, _ in pool.dispatched] == [node]
    assert pool.dispatched[0][1] is not None


class _RaisingDispatchPool(GraphPool):
    def submit_to_executor(self, node, executor):
        raise Boom("dispatch failed")


def test_raising_submit_to_executor_settles_the_node_instead_of_propagating():
    """The base schedule_node settles a dispatch failure on the node."""
    with _RaisingDispatchPool(max_workers=2) as pool:
        node = GraphFuture(lambda: 1)
        pool.submit(node)  # must not raise
        assert node.done() is True
        assert isinstance(node.exception(), Boom)


# ---------------------------------------------------------------- #
# Named error types: each subclasses the builtin it replaced
# ---------------------------------------------------------------- #
def test_cycle_error_is_a_value_error():  # CP-088
    """A cycle raises CycleError, still catchable as ValueError."""
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda x: x, a)
    a.arguments = {0: b}
    a.dependencies = [b]
    with pytest.raises(CycleError, match="dependency cycle detected") as caught:
        list(iter_postorder([a], lambda n: n.dependencies))
    assert isinstance(caught.value, ValueError)


def test_submit_does_not_raise_a_settled_nodes_exception():
    """submit() starts/joins evaluation and returns the resolved future; no raise."""
    node = GraphFuture(lambda: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        node.run()
    with GraphPool(max_workers=1) as pool:
        future = pool.submit(node)
        assert isinstance(future, Future)
        assert isinstance(future.exception(timeout=2), ZeroDivisionError)


def test_submit_raises_cycle_error_for_a_cycle():  # CP-098
    """submit() validates the declared graph synchronously."""
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda x: x, a)
    a.arguments = {0: b}
    a.dependencies = [b]
    with GraphPool(max_workers=1) as pool:
        with pytest.raises(CycleError, match="dependency cycle detected"):
            pool.submit(b)


def test_closed_pool_submit_cancels_the_reachable_graph():  # CP-097
    """A closed pool leaves submitted work cancelled, never newly scheduled."""
    pool = GraphPool(max_workers=1)
    pool.close()
    dep = GraphFuture(lambda: 1)
    root = GraphFuture(lambda x: x, dep)
    future = pool.submit(root)
    assert future.cancelled() is True
    assert dep.cancelled() is True
    assert root.cancelled() is True


def test_submit_creates_the_executor_and_runs_a_ready_body():  # CP-066
    """submit() ensures the executor and schedules the reachable graph."""
    ran = []

    def body():
        ran.append("ran")
        return 7

    pool = GraphPool(max_workers=1)
    try:
        node = GraphFuture(body)
        future = pool.submit(node)
        assert pool._executor is not None
        assert future.result(timeout=5) == 7
    finally:
        pool.close()
    assert ran == ["ran"]
