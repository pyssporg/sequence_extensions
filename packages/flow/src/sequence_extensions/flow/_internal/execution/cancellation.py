"""Derive why a cancelled graph future was cancelled.

The graph substrate cancels a node whose dependency settled with an
exception or was itself cancelled, and records no cause of its own.  Flow
derives the cause here: the run log names the failure behind a
dependency-blocked node, while a node the run cancelled itself stays a
plain cancellation.
"""

from __future__ import annotations

import concurrent.futures
from collections import deque

from sequence_extensions.futures.node import GraphFuture


class Cancellation:
    """Derive the failure cause behind a cancelled future chain."""

    @staticmethod
    def failed_dependency_error(future):
        """The nearest failed dependency's exception behind ``future``, or ``None``.

        ``future`` is a cancelled node or a future a node returned.  The walk is
        breadth-first over dependency edges: a dependency that settled with an
        exception is the cause; a cancelled dependency is descended through
        because it was itself blocked; a successful or still pending dependency
        is skipped.  ``None`` means no dependency failed, so the cancellation
        came from the pool (a run-level failure) instead.  Each future is
        visited once, so the cost is linear in edges and never recurses.
        """
        pending = deque(getattr(future, "dependencies", ()) or ())
        seen = set()
        while pending:
            dependency = pending.popleft()
            if isinstance(dependency, GraphFuture):
                dependency_future = dependency.future
                nested = dependency.dependencies
            elif isinstance(dependency, concurrent.futures.Future):
                dependency_future = dependency
                nested = ()
            else:
                continue
            marker = id(dependency_future)
            if marker in seen:
                continue
            seen.add(marker)
            if dependency_future.cancelled():
                pending.extend(nested)
                continue
            if not dependency_future.done():
                continue
            exc = dependency_future.exception()
            if exc is not None:
                return exc
        return None
