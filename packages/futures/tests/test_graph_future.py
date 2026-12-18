import concurrent.futures
import subprocess
import sys
import threading
import time
from concurrent.futures import CancelledError, Future

import pytest

from sequence_extensions import GraphFuture, GraphPool

# concurrent.futures.TimeoutError is a distinct class from the builtin
# TimeoutError on Python 3.10; catch both.
_TIMEOUT_ERRORS = (TimeoutError, concurrent.futures.TimeoutError)


def fn_1(x, y):
    assert not isinstance(x, Future)
    return x


def fn_2(x, y):
    assert not isinstance(x, Future)
    return x * 2


def internal_func_3(y):
    return y


def fn_3(y, x):
    assert not isinstance(y, Future)
    return GraphFuture(internal_func_3, y)


def fn_exception(x):
    raise RuntimeError("boom")


def create_dependency(x, y):
    assert not isinstance(x, Future)
    assert not isinstance(y, Future)
    return y


def test_nested_future_one_nest():
    """Test with mixed args and kwargs"""
    with GraphPool(max_workers=3) as executor:
        future_1 = GraphFuture(fn_1, 5, y=4)

        nested_future_1 = GraphFuture(fn_2, future_1, y=4)

        nested_future_1_result = executor.result(nested_future_1)

        assert nested_future_1_result == 10


def test_nested_future_one_nest_2():
    """Run with only args"""
    with GraphPool(max_workers=6) as executor:
        future_1 = GraphFuture(fn_1, 5, 4)

        nested_future_1 = GraphFuture(fn_2, future_1, 4)

        nested_future_1_result = executor.result(nested_future_1)

        assert nested_future_1_result == 10


def test_nested_future_one_nest_3():
    """Run with only kwargs"""
    with GraphPool(max_workers=6) as executor:
        future_1 = GraphFuture(fn_1, x=5, y=4)

        nested_future_1_result = executor.result(future_1)

        assert nested_future_1_result == 5


def test_nested_future_multinested():  # CP-067
    """Run with multinested, GraphFuture returned from first node"""
    with GraphPool(max_workers=6) as executor:
        future_1 = GraphFuture(fn_3, 5, 5)
        future_2 = GraphFuture(fn_2, future_1, None)
        res = executor.result(future_2)
        assert res == 10


def test_nested_future_multinested_2():  # CP-067
    """Run with multinested, GraphFuture returned from second node"""
    with GraphPool(max_workers=6) as executor:
        future_1 = GraphFuture(fn_2, 5, 5)
        future_2 = GraphFuture(fn_3, future_1, 5)
        res = executor.result(future_2)

        assert res == 10


def test_nested_future_chaining_keeps_node_identity():
    # White-box: the chaining design keeps the user-facing node intact (the
    # inner GraphFuture is chained onto its future, not swapped in). This is
    # an internal design invariant, not a behavioral contract.
    with GraphPool(max_workers=6) as executor:
        future_1 = GraphFuture(fn_3, 5, 5)
        future_2 = GraphFuture(fn_2, future_1, None)
        assert executor.result(future_2) == 10
        assert future_2.function == fn_2
        assert future_1.function == fn_3


def test_nested_future_split():  # CP-066
    """Split graph: 6 nodes in 3 dependency layers.

    Layer 1 (leaves): fn_1(5,4)=5, fn_1(2,4)=2, fn_2(2,4)=4, fn_2(4,8)=8
    Layer 2: dependency_future_1 = create_dependency(5, 2) -> 2
             dependency_future_2 = create_dependency(4, 8) -> 8
    Layer 3: dependency_future_3 = create_dependency(2, 8) -> 8
    """
    with GraphPool(max_workers=3) as executor:
        fn_1_1_future = GraphFuture(fn_1, 5, 4)

        fn_1_2_future = GraphFuture(fn_1, 2, 4)

        fn_2_1_future = GraphFuture(fn_2, 2, 4)

        fn_2_2_future = GraphFuture(fn_2, 4, 8)

        dependency_future_1 = GraphFuture(create_dependency, fn_1_1_future, fn_1_2_future)

        dependency_future_2 = GraphFuture(create_dependency, fn_2_1_future, fn_2_2_future)

        dependency_future_3 = GraphFuture(
            create_dependency, dependency_future_1, dependency_future_2
        )

        dependency_result = executor.result(dependency_future_3)
        assert dependency_result == 8


def test_diamond_graph_shared_dependency():  # CP-066
    """Diamond: two parents share one dependency; the shared node runs once."""
    calls = []

    def shared(x):
        calls.append(x)
        return x * 10

    def left(x):
        return x + 1

    def right(x):
        return x + 2

    def combine(a, b):
        return a + b

    with GraphPool(max_workers=4) as p:
        dep = GraphFuture(shared, 1)
        left_future = GraphFuture(left, dep)
        r = GraphFuture(right, dep)
        top = GraphFuture(combine, left_future, r)
        assert p.result(top) == 23  # (10+1) + (10+2)
        assert len(calls) == 1  # shared dependency executed exactly once


def test_exception():  # CP-068, CP-076
    """A node whose fn raises: the exception propagates from result()."""
    with GraphPool(max_workers=6) as executor:
        future_1 = GraphFuture(fn_exception, 45)
        with pytest.raises(RuntimeError, match="boom"):
            executor.result(future_1)
        # future state after the exception
        assert future_1.done() is True
        assert future_1.exception() is not None
        assert future_1.succeeded() is False


def test_unbound_node_fn_never_called():  # CP-066, CP-094
    """A node that is never bound to a pool never has its fn invoked."""
    called = []

    def never_run(x):
        called.append(x)
        return x

    node = GraphFuture(never_run, 1)
    # never passed to a pool -> fn must never be called
    assert called == []
    assert not node.future.done()

    # after submitting to a pool, the fn DOES run (lazy but eventually runnable)
    with GraphPool(max_workers=2) as p:
        assert p.result(node) == 1
    assert called == [1]


def test_graphfuture_requires_a_function():
    with pytest.raises(TypeError, match="function"):
        GraphFuture()


def test_graphfuture_kwargs_constructor():
    """GraphFuture(function=fn, args=(1,2)) works (no positional-only)."""
    with GraphPool(max_workers=2) as p:
        gf = GraphFuture(function=fn_1, args=(1, 2))
        assert p.result(gf) == 1


def test_graphfuture_positional_function_does_not_reserve_node_argument_names():
    """With a positional function, ``args`` and ``function`` are node kwargs."""

    def fn(args, function):
        return args, function

    with GraphPool(max_workers=2) as p:
        gf = GraphFuture(fn, args="hello", function=3)
        assert p.result(gf) == ("hello", 3)


def test_concurrent_submits_on_one_pool_are_safe():
    with GraphPool(max_workers=8) as p:
        nodes = [GraphFuture(fn_1, i, y=1) for i in range(20)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(p.submit, nodes))
        assert [node.result(wait_timeout=2) for node in nodes] == list(range(20))


@pytest.mark.flaky_timing
def test_cancelled_queued_node_does_not_run_its_body():  # CP-097
    called = []
    with GraphPool(max_workers=1) as p:
        p.submit(GraphFuture(lambda: time.sleep(0.2)))
        pending = GraphFuture(lambda: called.append(1))
        p.submit(pending)
        time.sleep(0.05)
    assert pending.cancelled() is True
    assert called == []


def test_submit_after_exit_cancels_the_whole_reachable_graph():  # CP-097
    pool = GraphPool(max_workers=1)
    pool.__exit__(None, None, None)
    dep = GraphFuture(lambda: 1)
    root = GraphFuture(fn_2, dep, 4)
    pool.submit(root)
    assert dep.cancelled() is True
    assert root.cancelled() is True


def test_pool_rejects_invalid_max_workers():
    with pytest.raises(ValueError, match="max_workers"):
        GraphPool(max_workers=0)
    with pytest.raises(ValueError, match="max_workers"):
        GraphPool(max_workers=True)


def test_pool_result_timeout_param():  # CP-068
    """GraphPool.result(graph_future, wait_timeout=None) — wait_timeout exists and works."""
    with GraphPool(max_workers=2) as p:
        gf = GraphFuture(lambda: (time.sleep(0.2), 42)[1])
        with pytest.raises(_TIMEOUT_ERRORS):
            p.result(gf, wait_timeout=0.01)
        # the node is still pending; give it time to finish, then read it
        assert gf.result(wait_timeout=2) == 42


def test_unbound_node_survives_unrelated_pool_exit():  # CP-097
    """Pool exit is pool-scoped: an unbound node (never wired to any pool)
    stays pending when an unrelated pool exits — cancellation no longer
    sweeps the whole process."""
    node = None
    with GraphPool(max_workers=2):
        node = GraphFuture(lambda: (time.sleep(5), 1)[1])  # never bound
        assert not node.future.done()
    # unrelated pool exited -> the unbound node is untouched
    assert node.future.done() is False
    assert node.future.cancelled() is False


def test_pool_exit_spares_other_pools_nodes():  # CP-097
    """Exiting pool A cancels only A's own nodes; a node bound to pool B
    survives A's exit and still completes (the concurrent-flows fix)."""
    pb = GraphPool(max_workers=1)
    try:
        b_node = GraphFuture(lambda: (time.sleep(0.3), 42)[1])
        pb.submit(b_node)  # pending/running on pb
        with GraphPool(max_workers=1):  # pool A: enters and exits
            pass  # A's exit must not cancel b_node
        assert not b_node.future.done()
        assert b_node.result(wait_timeout=2) == 42
    finally:
        pb.__exit__(None, None, None)


def test_submit_starts_ready_leaves():  # CP-066
    """submit() wires the graph and starts ready leaves without waiting."""
    with GraphPool(max_workers=2) as p:
        gf = GraphFuture(lambda: 7)
        p.submit(gf)
        assert gf.result(wait_timeout=2) == 7


def test_submit_is_idempotent():  # CP-066, CP-068
    """Submitting twice does not run the node twice."""
    calls = []

    def fn():
        calls.append(1)
        return len(calls)

    with GraphPool(max_workers=2) as p:
        gf = GraphFuture(fn)
        p.submit(gf)
        p.submit(gf)
        assert gf.result(wait_timeout=2) == 1
    assert calls == [1]


def test_submit_raises_on_cycle():  # CP-098
    """submit() detects dependency cycles synchronously (ValueError)."""
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda: 2, a)
    a.arguments[0] = b  # a now depends on b: cycle
    a.dependencies.append(b)
    with GraphPool(max_workers=2) as p:
        with pytest.raises(ValueError, match="cycle"):
            p.submit(b)


def test_submit_never_raises_settled_nodes_exception():  # CP-066
    """submit() returns the root future without raising its settled exception."""
    boom = GraphFuture(_instantly_raises)
    with pytest.raises(RuntimeError, match="boom"):
        boom.run()
    with GraphPool(max_workers=2) as p:
        future = p.submit(boom)
        assert isinstance(future, concurrent.futures.Future)
        assert isinstance(future.exception(timeout=2), RuntimeError)


def _instantly_raises():
    raise RuntimeError("boom")


def test_pool_shutdown_with_pending_nodes():  # CP-097
    """Pool shutdown with pending nodes: a bound-but-queued node (waiting
    behind a running blocker) is cancelled at __exit__."""
    blocker = GraphFuture(lambda: (time.sleep(0.5), 1)[1])
    pending = GraphFuture(lambda: 2)
    with GraphPool(max_workers=1) as p:
        with pytest.raises(_TIMEOUT_ERRORS):
            p.result(blocker, wait_timeout=0.05)  # starts running (sleeps)
        with pytest.raises(_TIMEOUT_ERRORS):
            p.result(pending, wait_timeout=0.05)  # queued behind the blocker
        assert not pending.future.done()
    # __exit__ cancelled the queued node
    assert pending.future.done() is True
    assert pending.future.cancelled() is True
    with pytest.raises(CancelledError):
        pending.result()


def test_chained_inner_future_raising():  # CP-067, CP-095
    """A returned inner future that raises fails the pool resolution; the outer
    node's own result stays the returned object."""
    returned = []

    def inner_raises(x):
        raise ValueError("inner failure")

    def returns_inner(x):
        inner = GraphFuture(inner_raises, x)
        returned.append(inner)
        return inner

    with GraphPool(max_workers=2) as p:
        outer = GraphFuture(returns_inner, 1)
        with pytest.raises(ValueError, match="inner failure"):
            p.result(outer)
        assert outer.done() is True
        assert outer.future.result() is returned[0]
        assert outer.exception() is None
        assert outer.succeeded() is True


def test_body_may_return_a_plain_future():  # CP-067
    """A returned plain future is joined without a worker waiting on it."""
    inner = Future()
    inner.set_result(7)
    with GraphPool(max_workers=1) as p:
        node = GraphFuture(lambda: inner)
        assert p.result(node, wait_timeout=5) == 7


def test_chained_inner_cycle_outer_settles():  # CP-067
    """A chained inner future that is cyclic (the fn returns the outer node
    itself): the outer settles with ValueError, no hang."""
    outer = None

    def returns_outer(x):
        return outer  # the inner future IS the outer node -> cycle

    outer = GraphFuture(returns_outer, 1)
    with GraphPool(max_workers=2) as p:
        with pytest.raises(ValueError, match="cycle"):
            p.result(outer, wait_timeout=2)
        assert outer.done() is True


def test_pool_cycle_detection_whitebox():
    # White-box test: fabricate a cycle by mutating private state (a now
    # depends on b, which depends on a). This exercises submit's DFS
    # back-edge detection; the public constructor cannot build a cycle.
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda x: x, a)
    # close the loop: a now depends on b
    a.arguments = {0: b}
    a.dependencies = [b]
    with GraphPool(max_workers=2) as p:
        with pytest.raises(ValueError, match="cycle"):
            p.result(a)
        # the pool is left usable after the cycle error
        fresh = GraphFuture(lambda: 7)
        assert p.result(fresh) == 7


def test_pool_cycle_detection_public_path():  # CP-066
    """Public-path cycle: a node that depends on itself (via post-hoc
    mutation) raises ValueError without deadlock."""
    a = GraphFuture(lambda: 1)
    a.arguments = {0: a}
    a.dependencies = [a]
    with GraphPool(max_workers=2) as p:
        with pytest.raises(ValueError, match="cycle"):
            p.result(a)


def test_submit_dedups_nodes():  # CP-066
    """White-box: calling pool.result twice keeps _nodes length stable."""
    with GraphPool(max_workers=2) as p:
        a = GraphFuture(lambda: 1)
        b = GraphFuture(lambda x: x + 1, a)
        assert p.result(b) == 2
        first_len = len(p._nodes)
        assert p.result(b) == 2
        assert len(p._nodes) == first_len


def test_double_submit_is_idempotent():  # CP-066
    """Submitting a graph twice does not double-run its node bodies."""
    calls = []

    def counted(x):
        calls.append(x)
        return x

    with GraphPool(max_workers=2) as p:
        a = GraphFuture(counted, 1)
        b = GraphFuture(lambda x: x, a)
        assert p.result(b) == 1
        # re-submit the same graph through the pool
        p.submit(a)
        p.submit(b)
        assert p.result(b) == 1
        assert len(calls) == 1


def test_succeeded_false_after_exception():  # CP-068, CP-076
    gf = GraphFuture(fn_exception, 1)
    with GraphPool(max_workers=2) as p:
        with pytest.raises(RuntimeError):
            p.result(gf)
    assert gf.done() is True
    assert gf.succeeded() is False


def test_graph_future_pool_smoke():
    """Chaining two GraphFutures through a GraphPool returns the final value."""

    def double(x):
        return x * 2

    def add(x, y):
        return x + y

    with GraphPool(max_workers=4) as pool:
        a = GraphFuture(double, 5)
        b = GraphFuture(add, a, 1)
        assert pool.result(b) == 11


def test_set_name():
    gf = GraphFuture(lambda: 1)
    assert gf.set_name("my_node") is gf
    assert gf.name == "my_node"


def test_succeeded():  # CP-068
    gf = GraphFuture(lambda: 1)
    assert gf.succeeded() is False
    with GraphPool(max_workers=2) as p:
        p.result(gf)
    assert gf.succeeded() is True


def test_str_repr_contain_name():
    gf = GraphFuture(lambda: 1).set_name("my_node")
    assert "my_node" in str(gf)
    assert "my_node" in repr(gf)


def test_future_passthroughs():  # CP-068
    with GraphPool(max_workers=2) as p:
        gf = GraphFuture(lambda: 42)
        assert gf.done() is False
        assert gf.cancelled() is False
        callbacks = []
        gf.add_done_callback(lambda f: callbacks.append(f))
        assert p.result(gf) == 42
        assert gf.done() is True
        assert gf.cancelled() is False
        assert gf.exception() is None
        assert len(callbacks) == 1


def test_pool_usable_without_context_manager():
    # a pool used without `with` still works (lazy executor); the atexit
    # shutdown hook guarantees the process does not hang at exit.
    p = GraphPool(max_workers=2)
    a = GraphFuture(lambda: 1)
    assert p.result(a) == 1


def test_lazy_pool_atexit_shutdown_no_hang():
    # contract: lazy pool use (no `with`) gets an atexit shutdown — the
    # process does not hang at exit. Run in a subprocess and assert it exits.
    code = (
        "from sequence_extensions import GraphFuture, GraphPool\n"
        "p = GraphPool(max_workers=2)\n"
        "a = GraphFuture(lambda: 1)\n"
        "assert p.result(a) == 1\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr


def test_pool_reentrant_enter_raises():
    # Public `with` protocol: a second `with` on the same pool raises.
    p = GraphPool(max_workers=2)
    with p:
        pass
    with pytest.raises(RuntimeError):
        with p:
            pass


def test_multi_dependency_node():  # CP-066
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda: 2)
    c = GraphFuture(lambda x, y: x + y, a, b)
    with GraphPool(max_workers=2) as p:
        assert p.result(c) == 3


def test_result_timeout():  # CP-068
    """Deterministic timeout test: worker signals it started, then blocks on
    an Event; the timeout must raise while the future is provably pending."""
    started = threading.Event()
    release = threading.Event()

    def slow():
        started.set()
        release.wait(5)
        return 42

    with GraphPool(max_workers=2) as p:
        gf = GraphFuture(slow)
        t = threading.Thread(target=lambda: p.result(gf))
        t.start()
        try:
            assert started.wait(5), "worker never started"
            with pytest.raises(_TIMEOUT_ERRORS):
                gf.result(wait_timeout=0.01)
        finally:
            release.set()
            t.join(5)
        assert gf.result(wait_timeout=5) == 42


def test_dependent_of_a_failed_node_is_cancelled():  # CP-076
    """A dependent of a failed node is cancelled; its body never runs."""
    ran = []

    def fails():
        raise RuntimeError("boom")

    def dependent_body(x):
        ran.append(x)
        return x

    with GraphPool(max_workers=2) as p:
        failed = GraphFuture(fails)
        dependent = GraphFuture(dependent_body, failed)
        seen = []
        settled = threading.Event()

        def record(future):
            seen.append(future)
            settled.set()

        dependent.add_done_callback(record)
        p.submit(dependent)
        with pytest.raises(RuntimeError, match="boom"):
            failed.result(wait_timeout=2)
        with pytest.raises(CancelledError):
            dependent.exception(wait_timeout=2)
        assert dependent.done() is True
        assert dependent.cancelled() is True
        assert dependent.succeeded() is False
        assert settled.wait(2) is True
        assert seen == [dependent.future]
    assert ran == []


def test_cancellation_is_transitive_across_a_chain():  # CP-076
    """Cancellation propagates through every downstream dependent."""
    ran = []

    def fails():
        raise RuntimeError("boom")

    def middle(x):
        ran.append("middle")
        return x

    def leaf(x):
        ran.append("leaf")
        return x

    with GraphPool(max_workers=2) as p:
        failed = GraphFuture(fails)
        middle_node = GraphFuture(middle, failed)
        leaf_node = GraphFuture(leaf, middle_node)
        p.submit(leaf_node)
        with pytest.raises(RuntimeError, match="boom"):
            failed.result(wait_timeout=2)
        for node in (middle_node, leaf_node):
            with pytest.raises(CancelledError):
                node.result(wait_timeout=2)
            assert node.done() is True
            assert node.cancelled() is True
    assert ran == []


def test_cancellation_cause_returns_direct_failed_dependency_exception():  # CP-100
    """The nearest failed dependency's exception object is the cause."""
    error = RuntimeError("boom")
    failed = GraphFuture(lambda: 1)
    failed.settle_exception(error)
    dependent = GraphFuture(lambda value: value, failed)
    assert dependent.cancellation_cause() is error
    assert dependent.dependencies == [failed]


def test_cancellation_cause_reads_plain_future_dependencies():  # CP-100
    """Plain futures are leaves: a failed one is a cause, a cancelled one is not."""
    error = RuntimeError("plain boom")
    failed = Future()
    failed.set_exception(error)
    node = GraphFuture(lambda value: value, failed)
    assert node.cancellation_cause() is error

    cancelled = Future()
    assert cancelled.cancel()
    cancelled_node = GraphFuture(lambda value: value, cancelled)
    assert cancelled_node.cancellation_cause() is None

    mixed = GraphFuture(lambda: 1)
    mixed.dependencies = [42, None, failed]
    assert mixed.cancellation_cause() is error


def test_cancellation_cause_descends_through_cancelled_graph_chain():  # CP-100
    """A cancelled dependency is descended through and duplicates are visited once."""
    error = RuntimeError("root boom")
    leaf = GraphFuture(lambda: 1)
    leaf.settle_exception(error)
    middle = GraphFuture(lambda: 1)
    middle.dependencies = [leaf]
    assert middle.future.cancel()
    top = GraphFuture(lambda: 1)
    top.dependencies = [middle, middle]
    assert top.future.cancel()
    assert top.cancellation_cause() is error


def test_cancellation_cause_skips_pending_and_successful_dependencies():  # CP-100
    """Pending and successful dependencies are skipped without mutation."""
    pending_graph = GraphFuture(lambda: 1)
    success_graph = GraphFuture(lambda: 1)
    success_graph.settle_result(10)
    pending_plain = Future()
    success_plain = Future()
    success_plain.set_result(2)
    node = GraphFuture(lambda: 1)
    node.dependencies = [pending_graph, success_graph, pending_plain, success_plain]
    assert node.cancellation_cause() is None
    assert node.dependencies == [pending_graph, success_graph, pending_plain, success_plain]
    assert pending_plain.done() is False

    error = RuntimeError("later boom")
    failed = Future()
    failed.set_exception(error)
    node.dependencies = [pending_graph, success_graph, failed]
    assert node.cancellation_cause() is error


def test_cancellation_cause_is_none_without_a_failed_dependency():  # CP-100
    """No failed dependency behind the node means no cause."""
    node = GraphFuture(lambda: 1)
    assert node.cancellation_cause() is None

    cancelled_leaf = GraphFuture(lambda: 1)
    assert cancelled_leaf.future.cancel()
    parent = GraphFuture(lambda: 1)
    parent.dependencies = [cancelled_leaf]
    assert parent.cancellation_cause() is None


def test_failure_does_not_cancel_independent_siblings():  # CP-076
    """A failed node cancels its dependents but not unrelated work."""
    with GraphPool(max_workers=2) as p:
        failed = GraphFuture(_instantly_raises)
        dependent = GraphFuture(lambda x: x, failed)
        sibling = GraphFuture(lambda: 42)
        p.submit(dependent)
        p.submit(sibling)
        with pytest.raises(RuntimeError, match="boom"):
            failed.result(wait_timeout=2)
        assert sibling.result(wait_timeout=2) == 42
        assert sibling.cancelled() is False
        with pytest.raises(CancelledError):
            dependent.result(wait_timeout=2)


def test_cancelled_dependent_read_raises_cancelled_error():  # CP-068, CP-076
    """Both the node read and the pool read raise CancelledError, never hang."""
    with GraphPool(max_workers=2) as p:
        failed = GraphFuture(_instantly_raises)
        dependent = GraphFuture(lambda x: x, failed)
        p.submit(dependent)
        with pytest.raises(RuntimeError, match="boom"):
            failed.result(wait_timeout=2)
        with pytest.raises(CancelledError):
            dependent.result(wait_timeout=2)
        with pytest.raises(CancelledError):
            p.result(dependent, wait_timeout=2)


class _ConstructOnlyPool(GraphPool):
    """A ``_PlanPool``-style subclass: records the graph, never schedules a node."""

    def __init__(self):
        super().__init__(max_workers=None)
        self.dispatched = []

    def ensure_executor(self):
        return

    def submit_to_executor(self, node, executor):
        self.dispatched.append(node)


def test_construct_only_subclass_inherits_dependency_cancellation():  # CP-076
    """A dispatch subclass reaches the rule through the pool's submit seam."""
    failed = GraphFuture(_instantly_raises)
    with pytest.raises(RuntimeError, match="boom"):
        failed.run()
    dependent = GraphFuture(lambda x: x, failed)
    pool = _ConstructOnlyPool()
    pool.submit(dependent)
    assert dependent.cancelled() is True
    assert dependent not in pool.dispatched
    with pytest.raises(CancelledError):
        dependent.result(wait_timeout=0.01)


def test_close_is_terminal_and_idempotent():  # CP-097
    """close() shuts the pool down and cannot be undone."""
    pool = GraphPool(max_workers=1)
    pool.close()
    pool.close()
    node = GraphFuture(lambda: 1)
    pool.submit(node)
    assert node.future.cancelled() is True
    with pytest.raises(RuntimeError):
        pool.__enter__()


def test_declared_state_is_not_frozen_after_submit():
    """GraphFuture carries no pool ownership or freeze after submit."""
    node = GraphFuture(lambda x: x, 1)
    with GraphPool(max_workers=1) as pool:
        assert pool.submit(node).result(timeout=5) == 1
        node.arguments = {0: 2}
        node.dependencies = []
        node.function = lambda x: x + 1
        assert node.arguments == {0: 2}


def test_submit_runs_returned_inner_graph_in_same_pool():  # CP-067
    """submit() starts a body-returned inner graph through the transient handler."""
    calls = []

    def inner_body():
        calls.append("inner")
        return 11

    def outer_body():
        calls.append("outer")
        return GraphFuture(inner_body)

    with GraphPool(max_workers=1) as pool:
        node = GraphFuture(outer_body)
        future = pool.submit(node)
        assert isinstance(future, concurrent.futures.Future)
        assert future.result(timeout=5) == 11
    assert calls == ["outer", "inner"]
