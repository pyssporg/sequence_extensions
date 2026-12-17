"""
The futures library: one front for dependency graphs and bounded attempts.

``GraphFuture`` nodes form a DAG whose functions run once their dependencies
complete; ``GraphPool`` drives scheduling and evaluation.  A node built with
``process=True`` runs each attempt in a child process with a timeout, retries,
and cancel/kill, so a deadline can really stop the work.  ``AttemptPolicy``
bundles the attempt options.  ``iter_postorder`` exposes the deterministic
dependency walk (leaves first) that the pool's bind uses, and
``dependency_graph`` returns that walk's adjacency.  The package imports no
sibling distribution and declares no runtime dependency.
"""

__version__ = "4.0.0"

from sequence_extensions.futures._internal.policy import AttemptPolicy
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
