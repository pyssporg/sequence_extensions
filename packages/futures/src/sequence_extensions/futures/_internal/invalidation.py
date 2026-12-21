"""Weak reverse-edge registry for eager downstream invalidation.

Edges point from a dependency state to the states that depend on it, across both
declared dependency edges and recorded returned-work edges.  The registry holds
only weak references to steps' states, so it never keeps a graph alive.
"""

import threading
import weakref

_lock = threading.RLock()
_reverse = weakref.WeakKeyDictionary()
_declared = weakref.WeakKeyDictionary()
_returned = weakref.WeakKeyDictionary()


def state_of(node):
    """Return the ``StepState`` carried by a graph node, or ``None``."""
    return getattr(node, "_state", None)


def _add_edge_locked(target, dependent):
    dependents = _reverse.get(target)
    if dependents is None:
        dependents = weakref.WeakSet()
        _reverse[target] = dependents
    dependents.add(dependent)


def _remove_edge_locked(target, dependent):
    dependents = _reverse.get(target)
    if dependents is None:
        return
    dependents.discard(dependent)
    if not dependents:
        _reverse.pop(target, None)


def replace_declared(source, targets):
    """Replace ``source``'s declared reverse edges with ``targets``."""
    new_targets = {target for target in targets if target is not None}
    with _lock:
        old = _declared.get(source)
        old_targets = set(old) if old is not None else set()
        for target in old_targets - new_targets:
            _remove_edge_locked(target, source)
        for target in new_targets - old_targets:
            _add_edge_locked(target, source)
        if new_targets:
            _declared[source] = weakref.WeakSet(new_targets)
        else:
            _declared.pop(source, None)


def set_returned(source, target):
    """Set or clear ``source``'s returned-work reverse edge."""
    with _lock:
        old = _returned.get(source)
        if old is target:
            return
        if old is not None:
            _remove_edge_locked(old, source)
        if target is None:
            _returned.pop(source, None)
        else:
            _returned[source] = target
            _add_edge_locked(target, source)


def _collect_dependents(source):
    seen = {id(source)}
    ordered = []
    with _lock:
        stack = [source]
        while stack:
            current = stack.pop()
            dependents = _reverse.get(current)
            if dependents is None:
                continue
            for dependent in list(dependents):
                key = id(dependent)
                if key in seen:
                    continue
                seen.add(key)
                ordered.append(dependent)
                stack.append(dependent)
    return ordered


def invalidate_dependents(source):
    """Clear cached outcomes on every transitive reverse dependent of ``source``."""
    for state in _collect_dependents(source):
        with state.lock:
            state.invalidate_locked()
