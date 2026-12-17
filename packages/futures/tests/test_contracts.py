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
    AlreadyBoundError,
    CycleError,
    GraphFuture,
    GraphPool,
    UnboundNodeError,
)
from sequence_extensions.futures.mechanics import normalise_exception, settle_exception

iter_postorder = GraphFuture.iter_postorder
dependency_graph = GraphFuture.dependency_graph
is_dependency = GraphFuture.is_dependency

_PUBLIC_SURFACE = [
    "AlreadyBoundError",
    "AttemptPolicy",
    "CycleError",
    "Edge",
    "GraphFuture",
    "GraphPool",
    "GraphShape",
    "UnboundNodeError",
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
        pool.bind(a)
        pool.bind(b)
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


def test_iter_postorder_honours_a_shared_visiting_set():
    """A node already in progress in the caller's set is a back-edge."""
    node = GraphFuture(lambda: 1)
    with pytest.raises(CycleError, match="dependency cycle detected"):
        list(iter_postorder([node], lambda n: n.dependencies, visiting={id(node)}))


def test_dependency_graph_maps_declared_edges_leaves_first():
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


def test_dependency_graph_omits_plain_futures():
    """A plain Future is awaited but is not a node in the extracted graph."""
    external = Future()
    node = GraphFuture(lambda x: x, external)

    graph = dependency_graph(node)

    assert list(graph) == [node]
    assert graph[node] == ()


def test_dependency_graph_rejects_a_cycle():
    """A cyclic declared graph raises instead of looping forever."""
    first = GraphFuture(lambda: 1)
    second = GraphFuture(lambda x: x, first)
    first.arguments = {0: second}
    first.dependencies = [second]

    with pytest.raises(ValueError, match="cycle"):
        dependency_graph(second)


def test_is_dependency_predicate():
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


def test_cross_pool_bind_is_rejected():
    """A node bound to one pool cannot be bound to another; the first pool wins."""
    with GraphPool(max_workers=2) as pool_a:
        node = GraphFuture(lambda: 42)
        pool_a.bind(node)
        with GraphPool(max_workers=2) as pool_b:
            with pytest.raises(ValueError, match="another GraphPool"):
                pool_b.bind(node)
        assert node.result(wait_timeout=5) == 42


def test_concurrent_cross_pool_bind_has_exactly_one_winner():
    """Two pools racing on one node: one binds, the other raises."""
    node = GraphFuture(lambda: 1)
    original = GraphPool.wire_node
    barrier = threading.Barrier(2)

    def synchronized(self, node, *, dispatch=True):
        barrier.wait(timeout=5)
        return original(self, node, dispatch=dispatch)

    pools = [GraphPool(max_workers=1), GraphPool(max_workers=1)]
    outcomes = []

    def attempt(pool):
        try:
            pool.bind(node)
            outcomes.append("bound")
        except AlreadyBoundError:
            outcomes.append("already-bound")

    GraphPool.wire_node = synchronized
    try:
        threads = [threading.Thread(target=attempt, args=(p,)) for p in pools]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
    finally:
        GraphPool.wire_node = original
        for pool in pools:
            pool.close()

    assert sorted(outcomes) == ["already-bound", "bound"]
    assert sum(node in pool._nodes for pool in pools) == 1


def test_foreign_pool_cannot_bind_a_reachable_dependency():
    """Ownership covers dependencies reachable from the requested root."""
    with GraphPool(max_workers=1) as pool_a:
        shared = GraphFuture(lambda: 1)
        pool_a.bind(shared)
        dependent = GraphFuture(lambda x: x, shared)
        with GraphPool(max_workers=1) as pool_b:
            with pytest.raises(AlreadyBoundError):
                pool_b.bind(dependent)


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


def test_graph_future_settle_exception_swallows_a_race_after_the_done_check():
    """The InvalidStateError branch is reached when done() and settle race."""
    node = GraphFuture(lambda: 1)
    node.future = _RacingFuture()
    node.settle_exception(Boom("late"))


def test_settle_exception_swallows_a_race_after_the_done_check():
    """The InvalidStateError branch is reached when done() and settle race."""
    settle_exception(_RacingFuture(), Boom("late"))


def test_graph_future_carries_the_staticmethod_aliases():
    """The three graph helpers are also static-method aliases on GraphFuture."""
    assert isinstance(GraphFuture.__dict__["is_dependency"], staticmethod)
    assert isinstance(GraphFuture.__dict__["iter_postorder"], staticmethod)
    assert isinstance(GraphFuture.__dict__["dependency_graph"], staticmethod)

    class LocalSubclass(GraphFuture):
        pass

    assert LocalSubclass.is_dependency is GraphFuture.is_dependency
    assert LocalSubclass.iter_postorder is GraphFuture.iter_postorder
    assert LocalSubclass.dependency_graph is GraphFuture.dependency_graph


def test_public_surface_is_exactly_nine_names():
    """The package root exposes the nine public names, in order."""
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
        executor.submit(node._run)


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
        pool.bind(node)  # must not raise
        assert node.done() is True
        assert isinstance(node.exception(), Boom)


# ---------------------------------------------------------------- #
# Named error types: each subclasses the builtin it replaced
# ---------------------------------------------------------------- #
def test_cycle_error_is_a_value_error():
    """A cycle raises CycleError, still catchable as ValueError."""
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda x: x, a)
    a.arguments = {0: b}
    a.dependencies = [b]
    with pytest.raises(CycleError, match="dependency cycle detected") as caught:
        list(iter_postorder([a], lambda n: n.dependencies))
    assert isinstance(caught.value, ValueError)


def test_already_bound_error_is_a_value_error():
    """A cross-pool bind raises AlreadyBoundError, still a ValueError."""
    with GraphPool(max_workers=1) as owner:
        node = GraphFuture(lambda: 1)
        owner.bind(node)
        with GraphPool(max_workers=1) as other:
            with pytest.raises(AlreadyBoundError, match="another GraphPool") as caught:
                other.bind(node)
    assert isinstance(caught.value, ValueError)


def test_unbound_node_error_is_a_runtime_error():
    """Reading an unbound node raises UnboundNodeError, still a RuntimeError."""
    node = GraphFuture(lambda: 1)
    with pytest.raises(UnboundNodeError, match="not bound") as caught:
        node.result()
    assert isinstance(caught.value, RuntimeError)


# ---------------------------------------------------------------- #
# Claim-only bind: claim and wire, never schedule
# ---------------------------------------------------------------- #
def test_bind_without_dispatch_claims_and_wires_but_never_schedules():
    """bind(dispatch=False) records the graph and takes ownership; no body runs."""
    ran = []

    def leaf():
        ran.append("leaf")
        return 1

    def top(x):
        ran.append("top")
        return x

    leaf_node = GraphFuture(leaf)
    top_node = GraphFuture(top, leaf_node)
    pool = GraphPool(max_workers=2)
    try:
        pool.bind(top_node, dispatch=False)

        assert pool._executor is None
        assert pool._nodes == [leaf_node, top_node]
        assert leaf_node._bound_pool is pool
        assert top_node._bound_pool is pool
        assert leaf_node.done() is False
        assert top_node.done() is False
        assert ran == []

        with GraphPool(max_workers=1) as other:
            with pytest.raises(AlreadyBoundError):
                other.bind(leaf_node)
    finally:
        pool.close()
    assert ran == []


def test_bind_without_dispatch_still_rejects_a_cycle():
    """A claim-only bind detects a dependency cycle without creating an executor."""
    first = GraphFuture(lambda: 1)
    second = GraphFuture(lambda x: x, first)
    first.arguments = {0: second}
    first.dependencies = [second]
    pool = GraphPool(max_workers=1)
    try:
        with pytest.raises(ValueError, match="cycle"):
            pool.bind(second, dispatch=False)
        assert pool._executor is None
    finally:
        pool.close()


def test_claim_only_bind_stays_schedulable():
    """A claim-only bind leaves the graph schedulable by a later dispatch."""
    ran = []

    def leaf():
        ran.append("leaf")
        return 2

    def top(x):
        ran.append("top")
        return x + 1

    leaf_node = GraphFuture(leaf)
    top_node = GraphFuture(top, leaf_node)
    pool = GraphPool(max_workers=2)
    try:
        pool.bind(top_node, dispatch=False)
        assert pool._executor is None
        assert top_node.done() is False

        pool.bind(top_node)
        assert top_node.result(wait_timeout=5) == 3
        assert leaf_node.result(wait_timeout=5) == 2
    finally:
        pool.close()
    assert ran == ["leaf", "top"]


def test_bind_default_still_dispatches_and_runs_the_body():
    """The default bind(graph_future) creates the executor and runs the reachable graph."""
    ran = []

    def body():
        ran.append("ran")
        return 7

    pool = GraphPool(max_workers=1)
    try:
        node = GraphFuture(body)
        pool.bind(node)
        assert pool._executor is not None
        assert node.result(wait_timeout=5) == 7
    finally:
        pool.close()
    assert ran == ["ran"]
