"""
graph_future — the futures library's one front.

``GraphFuture`` nodes form a DAG: a node's ``function`` is executed once all
of its dependency nodes (passed as GraphFuture arguments) have completed, and
their results are substituted in.  Scheduling is event-driven (callback based)
with a bounded ``ThreadPoolExecutor``, so no polling or scheduler loop is
needed.  ``GraphPool`` lazily creates the executor, so it may be used with or
without the ``with`` statement (though the context manager form guarantees the
executor is shut down).  A node built with ``process=True`` runs each attempt
in a child process with a timeout, retries, and cancel/kill.

This module is the public module path: it re-exports all twelve public names.
The implementation lives in the private sibling modules ``_attempt``,
``_errors``, ``_policy``, ``_process``, ``_settlement``, ``_node``,
``_traversal``, and ``_pool``.  ``is_dependency``,
``iter_postorder``, and ``dependency_graph`` are also reachable as
static-method aliases on :class:`GraphFuture`.
"""

from ._errors import AlreadyBoundError, CycleError, UnboundNodeError
from ._node import GraphFuture, is_dependency
from ._policy import AttemptPolicy
from ._pool import GraphPool
from ._settlement import normalise_exception, settle_exception
from ._traversal import dependency_graph, iter_postorder

__all__ = [
    "AlreadyBoundError",
    "AttemptPolicy",
    "CycleError",
    "GraphFuture",
    "GraphPool",
    "UnboundNodeError",
    "dependency_graph",
    "is_dependency",
    "iter_postorder",
    "normalise_exception",
    "settle_exception",
]
