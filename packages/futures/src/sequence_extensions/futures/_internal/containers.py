"""Rebuild nested containers with every leaf passed to a resolver."""

import concurrent.futures
from collections.abc import Mapping


class Containers:
    """Resolve future leaves inside nested containers, keeping container shape."""

    @staticmethod
    def default_resolve(value):
        """Resolve a leaf: a future's ``result()``, any other value unchanged."""
        if isinstance(value, concurrent.futures.Future):
            return value.result()
        return value

    @staticmethod
    def resolve_containers(structure, *, resolve=None):
        """Rebuild ``structure`` with every non-container leaf passed to ``resolve``.

        ``resolve`` is called exactly once per leaf, in traversal order, and its
        exception propagates.  The default resolver returns
        ``concurrent.futures.Future.result()`` for a future and the value itself
        for anything else; ``GraphFuture`` is not a
        ``concurrent.futures.Future``, so it is not resolved by default.

        Containers keep their shape: ``list`` stays a list, ``tuple`` a tuple
        (a namedtuple, and a tuple subclass whose constructor accepts the item
        sequence, are rebuilt as their own type, else as a plain tuple), ``set``
        and ``frozenset`` keep their type, and any ``Mapping`` — including a
        non-dict one such as ``MappingProxyType`` — becomes a plain ``dict``.
        Values are walked and keys are not: a dict key is never passed to
        ``resolve``.

        Traversal order is deterministic for mappings (insertion order) and
        sequences (item order).  A set or frozenset has no meaningful iteration
        order, so which leaf ``resolve`` sees first there is unspecified and must
        not be relied on; only the resulting set's membership is defined.
        """
        if resolve is None:
            resolve = Containers.default_resolve
        return Containers.collect(structure, resolve)

    @staticmethod
    def collect(value, resolve):
        """Walk one ``value``: containers rebuilt, leaves resolved once."""
        if isinstance(value, Mapping):
            return {key: Containers.collect(item, resolve) for key, item in value.items()}
        if isinstance(value, list):
            return [Containers.collect(item, resolve) for item in value]
        if isinstance(value, tuple):
            items = [Containers.collect(item, resolve) for item in value]
            if hasattr(value, "_fields"):
                return type(value)(*items)
            try:
                return type(value)(items)
            except Exception:
                return tuple(items)
        if isinstance(value, (set, frozenset)):
            return type(value)(Containers.collect(item, resolve) for item in value)
        return resolve(value)
