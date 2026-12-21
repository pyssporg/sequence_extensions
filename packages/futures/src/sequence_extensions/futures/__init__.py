"""Recursive futures: one step, a read-only graph, and a bounded evaluation pool."""

from ._internal.errors import BusyStepError, CycleError, UnavailableInputError
from ._internal.policy import AttemptPolicy
from .recursive_future import RecursiveFuture, unpack
from .recursive_graph import (
    Edge,
    FailureOrigin,
    GraphShape,
    RecursiveGraph,
    dependency_graph,
    iter_postorder,
    snapshot,
    validate,
)
from .recursive_pool import Evaluation, RecursivePool

__version__ = "5.0.0"

__all__ = [
    "AttemptPolicy",
    "BusyStepError",
    "CycleError",
    "Edge",
    "Evaluation",
    "FailureOrigin",
    "GraphShape",
    "RecursiveFuture",
    "RecursiveGraph",
    "RecursivePool",
    "UnavailableInputError",
    "dependency_graph",
    "iter_postorder",
    "snapshot",
    "unpack",
    "validate",
]
