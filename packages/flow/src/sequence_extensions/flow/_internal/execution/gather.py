"""``gather``: resolve flow-node values inside a container without blocking."""

from __future__ import annotations

import concurrent.futures
from collections.abc import Mapping

from sequence_extensions.futures.mechanics import resolve_containers

from ..config.context import current_context
from ..graph import FlowNode

MAX_CONTAINER_DEPTH = 200


def is_dependency(value) -> bool:
    from sequence_extensions.futures import GraphFuture

    return isinstance(value, (FlowNode, GraphFuture, concurrent.futures.Future))


def contains_dependency(value, seen=None, _depth: int = 0) -> bool:
    if is_dependency(value):
        return True
    if _depth >= MAX_CONTAINER_DEPTH:
        return False
    if isinstance(value, Mapping):
        if seen is None:
            seen = set()
        marker = id(value)
        if marker in seen:
            return False
        seen.add(marker)
        try:
            return any(contains_dependency(v, seen, _depth + 1) for v in value.values())
        finally:
            seen.discard(marker)
    if isinstance(value, (list, tuple, set, frozenset)):
        if seen is None:
            seen = set()
        marker = id(value)
        if marker in seen:
            return False
        seen.add(marker)
        try:
            return any(contains_dependency(v, seen, _depth + 1) for v in value)
        finally:
            seen.discard(marker)
    return False


class Slot:
    __slots__ = ("index",)

    def __init__(self, index):
        self.index = index

    def __reduce__(self):
        return (make_slot, (self.index,))


def make_slot(index):
    return Slot(index)


def enter_gather(value, seen, _depth):
    if _depth >= MAX_CONTAINER_DEPTH:
        raise ValueError("gather() container is deeper than the supported limit")
    if seen is None:
        seen = set()
    marker = id(value)
    if marker in seen:
        raise ValueError("gather() cannot resolve a cyclic container")
    seen.add(marker)
    return seen, marker


def scan_template(value, items, seen=None, _depth: int = 0):
    if is_dependency(value):
        items.append(value)
        return Slot(len(items) - 1)
    if isinstance(value, Mapping):
        seen, marker = enter_gather(value, seen, _depth)
        try:
            return {
                key: scan_template(item, items, seen, _depth + 1)
                for key, item in value.items()
            }
        finally:
            seen.discard(marker)
    if isinstance(value, list):
        seen, marker = enter_gather(value, seen, _depth)
        try:
            return [scan_template(item, items, seen, _depth + 1) for item in value]
        finally:
            seen.discard(marker)
    if isinstance(value, tuple):
        seen, marker = enter_gather(value, seen, _depth)
        try:
            planned = [scan_template(item, items, seen, _depth + 1) for item in value]
        finally:
            seen.discard(marker)
        if hasattr(value, "_fields"):
            return type(value)(*planned)
        try:
            return type(value)(planned)
        except Exception:
            return tuple(planned)
    if isinstance(value, (set, frozenset)):
        seen, marker = enter_gather(value, seen, _depth)
        try:
            return type(value)(scan_template(item, items, seen, _depth + 1) for item in value)
        finally:
            seen.discard(marker)
    return value


def fill(template, values):
    def resolve(item):
        return values[item.index] if isinstance(item, Slot) else item

    return resolve_containers(template, resolve=resolve)


def gather(value):
    """Return a node handle for ``value`` with its futures replaced by results."""
    ctx = current_context()
    if ctx is None or ctx.graph is None:
        raise RuntimeError("gather() requires an active flow graph")
    if is_dependency(value):
        template = [Slot(0)]
        deps = [value]
    else:
        if not isinstance(value, (list, tuple, Mapping, set, frozenset)):
            value = list(value)
        deps = []
        template = scan_template(value, deps)
    node = ctx.graph.gather_node(template, deps, ctx)
    ctx.executor.on_submitted(node, ctx)
    return node
