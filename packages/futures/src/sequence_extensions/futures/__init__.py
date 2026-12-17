"""
The futures library: one front for dependency graphs and bounded attempts.

``GraphFuture`` nodes form a DAG whose functions run once their dependencies
complete; ``GraphPool`` drives scheduling and evaluation.  A node built with
``process=True`` runs each attempt in a child process with a timeout, retries,
and cancel/kill, so a deadline can really stop the work.  ``AttemptPolicy``
bundles the attempt options.  Graph helpers are static methods on
``GraphFuture`` (``iter_postorder``, ``dependency_graph``, ``is_dependency``);
settlement helpers live on the ``mechanics`` module path; shape snapshots
(``Edge``, ``GraphShape``, ``snapshot``) are re-exported from the facade and
also live on the ``shape`` module path.  ``node``, ``policy``, and ``pool`` are
the module paths for the three main objects.  The package imports no sibling
distribution and declares no runtime dependency.
"""

__version__ = "4.0.0"

from sequence_extensions.futures._internal.errors import (
    AlreadyBoundError,
    CycleError,
    UnboundNodeError,
)
from sequence_extensions.futures.node import GraphFuture
from sequence_extensions.futures.policy import AttemptPolicy
from sequence_extensions.futures.pool import GraphPool
from sequence_extensions.futures.shape import Edge, GraphShape, snapshot

__all__ = [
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
