"""Flow-local structural substitution used by ``gather``."""

from __future__ import annotations

from ..containers import walk_containers


def resolve_containers(value, *, resolve):
    return walk_containers(value, leaf=resolve)
