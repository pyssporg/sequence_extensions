"""``gather``: resolve flow-node values inside a container without blocking."""

from __future__ import annotations

import concurrent.futures
from collections.abc import Mapping

from sequence_extensions.futures.mechanics import resolve_containers

from .._config.context import current_context
from .._graph import FlowNode

_MAX_CONTAINER_DEPTH = 200


def is_dependency(value) -> bool:
    from sequence_extensions.futures import GraphFuture

    return isinstance(value, (FlowNode, GraphFuture, concurrent.futures.Future))


def _contains_dependency(value, _seen=None, _depth: int = 0) -> bool:
    if is_dependency(value):
        return True
    if _depth >= _MAX_CONTAINER_DEPTH:
        return False
    if isinstance(value, Mapping):
        if _seen is None:
            _seen = set()
        marker = id(value)
        if marker in _seen:
            return False
        _seen.add(marker)
        try:
            return any(_contains_dependency(v, _seen, _depth + 1) for v in value.values())
        finally:
            _seen.discard(marker)
    if isinstance(value, (list, tuple, set, frozenset)):
        if _seen is None:
            _seen = set()
        marker = id(value)
        if marker in _seen:
            return False
        _seen.add(marker)
        try:
            return any(_contains_dependency(v, _seen, _depth + 1) for v in value)
        finally:
            _seen.discard(marker)
    return False


class _Slot:
    __slots__ = ("index",)

    def __init__(self, index):
        self.index = index

    def __reduce__(self):
        return (_make_slot, (self.index,))


def _make_slot(index):
    return _Slot(index)


def _enter_gather(value, _seen, _depth):
    if _depth >= _MAX_CONTAINER_DEPTH:
        raise ValueError("gather() container is deeper than the supported limit")
    if _seen is None:
        _seen = set()
    marker = id(value)
    if marker in _seen:
        raise ValueError("gather() cannot resolve a cyclic container")
    _seen.add(marker)
    return _seen, marker


def _scan_template(value, items, _seen=None, _depth: int = 0):
    if is_dependency(value):
        items.append(value)
        return _Slot(len(items) - 1)
    if isinstance(value, Mapping):
        _seen, marker = _enter_gather(value, _seen, _depth)
        try:
            return {
                key: _scan_template(item, items, _seen, _depth + 1)
                for key, item in value.items()
            }
        finally:
            _seen.discard(marker)
    if isinstance(value, list):
        _seen, marker = _enter_gather(value, _seen, _depth)
        try:
            return [_scan_template(item, items, _seen, _depth + 1) for item in value]
        finally:
            _seen.discard(marker)
    if isinstance(value, tuple):
        _seen, marker = _enter_gather(value, _seen, _depth)
        try:
            planned = [_scan_template(item, items, _seen, _depth + 1) for item in value]
        finally:
            _seen.discard(marker)
        if hasattr(value, "_fields"):
            return type(value)(*planned)
        try:
            return type(value)(planned)
        except Exception:
            return tuple(planned)
    if isinstance(value, (set, frozenset)):
        _seen, marker = _enter_gather(value, _seen, _depth)
        try:
            return type(value)(_scan_template(item, items, _seen, _depth + 1) for item in value)
        finally:
            _seen.discard(marker)
    return value


def _fill(template, values):
    def resolve(item):
        return values[item.index] if isinstance(item, _Slot) else item

    return resolve_containers(template, resolve=resolve)


def gather(value):
    """Return a node handle for ``value`` with its futures replaced by results."""
    ctx = current_context()
    if ctx is None or ctx.graph is None:
        raise RuntimeError("gather() requires an active flow graph")
    if is_dependency(value):
        template = [_Slot(0)]
        deps = [value]
    else:
        if not isinstance(value, (list, tuple, Mapping, set, frozenset)):
            value = list(value)
        deps = []
        template = _scan_template(value, deps)
    node = ctx.graph._gather_node(template, deps, ctx)
    ctx.executor._on_submitted(node, ctx)
    return node
