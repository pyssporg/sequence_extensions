"""``gather``: resolve flow-node values inside a container without blocking."""

from __future__ import annotations

import concurrent.futures
from collections.abc import Mapping

from ..config.context import Context
from ..containers import walk_containers
from ..occurrences import occurrence_of
from ..planning.resolution import NodeResolver
from .container_substitute import resolve_containers

MAX_CONTAINER_DEPTH = 200


class Slot:
    __slots__ = ("index",)

    def __init__(self, index):
        self.index = index

    def __reduce__(self):
        return (make_slot, (self.index,))

    @staticmethod
    def make_slot(index):
        return Slot(index)


make_slot = Slot.make_slot


class _GatherGuard:
    __slots__ = ("seen",)

    def __init__(self, seen):
        self.seen = seen

    def enter(self, value, depth):
        self.seen, marker = Gather.enter_gather(value, self.seen, depth)
        return marker

    def exit(self, marker):
        self.seen.discard(marker)


class Gather:
    """Plan, fill, and submit ``gather`` containers of dependencies."""

    @staticmethod
    def is_flow_node(value) -> bool:
        return occurrence_of(value) is not None

    @staticmethod
    def is_dependency(value) -> bool:
        from sequence_extensions.futures import RecursiveFuture

        return Gather.is_flow_node(value) or isinstance(
            value, (RecursiveFuture, concurrent.futures.Future)
        )

    @staticmethod
    def contains_dependency(value, seen=None, _depth: int = 0) -> bool:
        if Gather.is_dependency(value):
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
                return any(
                    Gather.contains_dependency(v, seen, _depth + 1) for v in value.values()
                )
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
                return any(Gather.contains_dependency(v, seen, _depth + 1) for v in value)
            finally:
                seen.discard(marker)
        return False

    @staticmethod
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

    @staticmethod
    def scan_template(value, items, seen=None, _depth: int = 0):
        def leaf(item):
            if Gather.is_dependency(item):
                items.append(item)
                return Slot(len(items) - 1)
            return item

        return walk_containers(
            value,
            leaf=leaf,
            is_leaf=Gather.is_dependency,
            guard=_GatherGuard(seen),
            start_depth=_depth,
        )

    @staticmethod
    def fill(template, values):
        def resolve(item):
            return values[item.index] if isinstance(item, Slot) else item

        return resolve_containers(template, resolve=resolve)

    @staticmethod
    def gather(value):
        """Return the gather occurrence's future handle for ``value``."""
        ctx = Context.current_context()
        if ctx is None or ctx.graph is None:
            raise RuntimeError("gather() requires an active flow graph")
        if Gather.is_dependency(value):
            template = [Slot(0)]
            deps = [value]
        else:
            if not isinstance(value, (list, tuple, Mapping, set, frozenset)):
                value = list(value)
            deps = []
            template = Gather.scan_template(value, deps)
        node = NodeResolver.gather_node(ctx.graph, template, deps, ctx)
        ctx.executor.on_submitted(node, ctx)
        return node._future


gather = Gather.gather
