"""
Dependency-graph layer: the thread-pool execution substrate.

``GraphFuture`` nodes form a DAG whose functions run on a bounded
``ThreadPoolExecutor`` once their dependencies complete; ``GraphPool``
drives the scheduling and evaluation of such a graph.  ``iter_postorder``
exposes the deterministic dependency walk (leaves first) that the pool's
bind uses, and ``dependency_graph`` returns that walk's adjacency.  The
package imports no sibling distribution and declares no runtime dependency.
"""

__version__ = "4.0.0"

from sequence_extensions.futures.graph_future import (
    AlreadyBoundError,
    CycleError,
    GraphFuture,
    GraphPool,
    UnboundNodeError,
    dependency_graph,
    is_dependency,
    iter_postorder,
    normalise_exception,
    settle_exception,
)
from sequence_extensions.futures.process_future import ProcessFuture

__all__ = [
    "AlreadyBoundError",
    "CycleError",
    "GraphFuture",
    "GraphPool",
    "ProcessFuture",
    "UnboundNodeError",
    "dependency_graph",
    "is_dependency",
    "iter_postorder",
    "normalise_exception",
    "settle_exception",
]
