"""Flow-local structural substitution used by ``gather``."""

from collections.abc import Mapping


def resolve_containers(value, *, resolve):
    if isinstance(value, Mapping):
        return {key: resolve_containers(item, resolve=resolve) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_containers(item, resolve=resolve) for item in value]
    if isinstance(value, tuple):
        planned = [resolve_containers(item, resolve=resolve) for item in value]
        if hasattr(value, "_fields"):
            return type(value)(*planned)
        try:
            return type(value)(planned)
        except Exception:
            return tuple(planned)
    if isinstance(value, (set, frozenset)):
        return type(value)(resolve_containers(item, resolve=resolve) for item in value)
    return resolve(value)
