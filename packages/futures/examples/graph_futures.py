"""Dependency-graph futures: one small function per behaviour.

Each function here showcases a minimal ``RecursiveFuture`` / ``RecursivePool`` use and
returns a plain value.  The command-line runner is ``cli.py``.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

from sequence_extensions import RecursiveFuture, RecursivePool


def add(a, b):
    return a + b


def scale(value, factor):
    return value * factor


def outer(value=20):
    """Return another future; the pool forwards its result through this node."""
    return RecursiveFuture(lambda: value).set_name("inner")


def diamond_graph(base_value=10, left_factor=2, right_factor=3):
    """Evaluate one diamond DAG and return the total."""
    with RecursivePool(max_workers=4) as pool:
        base = RecursiveFuture(lambda: base_value).set_name("base")
        left = RecursiveFuture(scale, base, left_factor).set_name("left")
        right = RecursiveFuture(scale, base, right_factor).set_name("right")
        total = RecursiveFuture(add, left, right).set_name("total")
        return pool.result(total)


def chained_future(value=20):
    """Return the result of a node whose body returns another future."""
    with RecursivePool(max_workers=1) as pool:
        return pool.result(RecursiveFuture(outer, value))


def plain_future_dependency(value=4, factor=5):
    """Depend on a plain ``concurrent.futures.Future`` outside the graph."""
    with RecursivePool(max_workers=1) as pool:
        with ThreadPoolExecutor(max_workers=1) as executor:
            plain = executor.submit(lambda: value)
            return pool.result(RecursiveFuture(scale, plain, factor))


def node_error():
    """Show that a node's exception propagates from ``pool.result()``."""
    with RecursivePool(max_workers=1) as pool:
        try:
            pool.result(RecursiveFuture(lambda: 1 / 0).set_name("bad"))
        except ZeroDivisionError as exc:
            return type(exc).__name__
    raise AssertionError("node error did not propagate")


def wait_timeout(sleep_seconds=0.2, timeout=0.01):
    """Show that ``wait_timeout`` bounds the wait, raising ``TimeoutError``."""
    with RecursivePool(max_workers=1) as pool:
        try:
            pool.result(
                RecursiveFuture(lambda: time.sleep(sleep_seconds)).set_name("slow"),
                timeout=timeout,
            )
        except TimeoutError as exc:
            return type(exc).__name__
    raise AssertionError("wait_timeout did not expire")
