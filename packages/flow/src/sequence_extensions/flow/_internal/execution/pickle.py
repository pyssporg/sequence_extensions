"""Pickle transport for a NodeFunction crossing the process boundary."""

from __future__ import annotations

import importlib
import itertools
import pickle
import re
import sys
import threading

ALIAS_LOCK = threading.Lock()
ALIAS_COUNTERS: dict[str, itertools.count] = {}


class NodePickling:
    """Pickle transport for a NodeFunction crossing the process boundary."""

    @staticmethod
    def register_alias(fn, name: str) -> tuple[str, str] | None:
        module = sys.modules.get(getattr(fn, "__module__", None))
        if module is None:
            return None
        module_name = fn.__module__
        with ALIAS_LOCK:
            counter = ALIAS_COUNTERS.get(module_name)
            if counter is None:
                counter = ALIAS_COUNTERS[module_name] = itertools.count()
            tag = next(counter)
        stem = re.sub(r"\W+", "_", getattr(fn, "__qualname__", "") or name)
        alias = f"__seqext_node_fn_{stem}_{tag}"
        setattr(module, alias, fn)
        return (module_name, alias)

    @staticmethod
    def reduce_node_function(self):
        alias = getattr(self, "_pickle_alias", None)
        if alias is None:
            raise pickle.PicklingError(
                f"node '{self.name}' is not picklable: its function has no importable module"
            )
        return (
            NodePickling.rebuild_node_function,
            (
                alias,
                self.retries,
                self.retry_delay_seconds,
                self.timeout,
                self.auto_resolve,
                self.name,
            ),
        )

    @staticmethod
    def rebuild_node_function(
        alias, retries, retry_delay_seconds, timeout, auto_resolve, name
    ):
        from .node import NodeFunction

        module = sys.modules.get(alias[0])
        if module is None:
            try:
                module = importlib.import_module(alias[0])
            except Exception as exc:
                raise pickle.UnpicklingError(
                    f"node module {alias[0]!r} is not importable"
                ) from exc
        fn = getattr(module, alias[1], None) if module is not None else None
        if fn is None:
            raise pickle.UnpicklingError(f"node function {alias!r} is not importable")
        return NodeFunction(
            fn,
            retries=retries,
            retry_delay_seconds=retry_delay_seconds,
            timeout=timeout,
            auto_resolve=auto_resolve,
            name=name,
            _alias=alias,
        )


register_alias = NodePickling.register_alias
reduce_node_function = NodePickling.reduce_node_function
rebuild_node_function = NodePickling.rebuild_node_function
