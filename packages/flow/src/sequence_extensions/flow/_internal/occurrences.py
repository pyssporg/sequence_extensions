"""Flow occurrence registry: RecursiveFuture handle -> FlowNode metadata."""

from __future__ import annotations

import threading
import weakref

_LOCK = threading.RLock()
_OCCURRENCES: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def register_occurrence(future, node):
    """Record that ``future`` is the current handle for occurrence ``node``."""
    if future is None or node is None:
        return
    with _LOCK:
        _OCCURRENCES[future] = weakref.ref(node)


def occurrence_of(value):
    """Return the FlowNode metadata for a handle or FlowNode, else None."""
    if value is None:
        return None
    from .graph import FlowNode

    if isinstance(value, FlowNode):
        return value
    try:
        with _LOCK:
            reference = _OCCURRENCES.get(value)
    except TypeError:
        return None
    return None if reference is None else reference()
