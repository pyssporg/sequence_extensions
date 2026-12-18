"""Shared structural container traversal and rebuild for flow internals."""

from __future__ import annotations

from collections.abc import Mapping


def walk_containers(
    value,
    *,
    leaf,
    mapping_types=(Mapping,),
    is_leaf=None,
    guard=None,
    set_fallback=False,
    start_depth=0,
):
    """Rebuild containers around ``leaf`` results.

    Performance and rebuild semantics stay per-caller: Mapping becomes dict,
    tuples keep namedtuple/supporting-subclass form with plain-tuple fallback,
    and sets rebuild their own type (optionally falling back to ``set``).
    ``guard`` may wrap container entry/exit with ``enter(value, depth)`` and
    ``exit(token)``.
    """

    def enter(item, depth):
        return guard.enter(item, depth) if guard is not None else None

    def leave(token):
        if guard is not None:
            guard.exit(token)

    def visit(item, depth):
        if is_leaf is not None and is_leaf(item):
            return leaf(item)
        if isinstance(item, mapping_types):
            token = enter(item, depth)
            try:
                return {key: visit(child, depth + 1) for key, child in item.items()}
            finally:
                leave(token)
        if isinstance(item, list):
            token = enter(item, depth)
            try:
                return [visit(child, depth + 1) for child in item]
            finally:
                leave(token)
        if isinstance(item, tuple):
            token = enter(item, depth)
            try:
                planned = [visit(child, depth + 1) for child in item]
            finally:
                leave(token)
            if hasattr(item, "_fields"):
                return type(item)(*planned)
            try:
                return type(item)(planned)
            except Exception:
                return tuple(planned)
        if isinstance(item, (set, frozenset)):
            token = enter(item, depth)
            try:
                if set_fallback:
                    planned = [visit(child, depth + 1) for child in item]
                    try:
                        return type(item)(planned)
                    except Exception:
                        return set(planned)
                return type(item)(visit(child, depth + 1) for child in item)
            finally:
                leave(token)
        return leaf(item)

    return visit(value, start_depth)
