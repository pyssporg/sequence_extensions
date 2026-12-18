"""Explicit combined graph of declared dependency and returned-work wait edges."""

from .errors import CycleError


class WaitGraph:
    """Directed edges ``source -> target`` where source waits on target.

    Declared dependency edges and returned-work wait edges live in one graph so
    a cycle spanning both kinds is detected before any wait can hang.
    """

    def __init__(self):
        self._edges = {}

    def add(self, source, target) -> bool:
        """Add source waiting on target; return False when it would create a cycle."""
        if source is target:
            return False
        edges = self._edges
        stack = [target]
        seen = set()
        while stack:
            current = stack.pop()
            if current is source:
                return False
            key = id(current)
            if key in seen:
                continue
            seen.add(key)
            stack.extend(edges.get(current, ()))
        edges.setdefault(source, set()).add(target)
        return True

    def add_or_raise(self, source, target) -> None:
        if not self.add(source, target):
            raise CycleError("dependency cycle detected")

    def remove(self, source, target) -> None:
        targets = self._edges.get(source)
        if targets is not None:
            targets.discard(target)
            if not targets:
                self._edges.pop(source, None)

    def drop_outgoing(self, node) -> None:
        self._edges.pop(node, None)

    def drop(self, node) -> None:
        """Remove every edge involving ``node``, incoming and outgoing."""
        self._edges.pop(node, None)
        for source, targets in list(self._edges.items()):
            targets.discard(node)
            if not targets:
                self._edges.pop(source, None)
