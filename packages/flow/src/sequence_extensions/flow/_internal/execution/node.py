"""``@node`` and :class:`NodeFunction`: decoration, policy, submit, pickle transport."""

from __future__ import annotations

import functools
import importlib
import itertools
import pickle
import re
import sys
import threading

from ..config.context import Context
from ..config.options import UNSET, OptionChecks
from ..planning.resolution import NodeResolver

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
                self.save_payloads,
            ),
        )

    @staticmethod
    def rebuild_node_function(
        alias,
        retries,
        retry_delay_seconds,
        timeout,
        auto_resolve,
        name,
        save_payloads=UNSET,
    ):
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
            save_payloads=save_payloads,
            auto_resolve=auto_resolve,
            name=name,
            _alias=alias,
        )


register_alias = NodePickling.register_alias
reduce_node_function = NodePickling.reduce_node_function
rebuild_node_function = NodePickling.rebuild_node_function


class NodeFunction:
    """The callable ``@node`` returns: one lazy ``RecursiveFuture`` handle per call."""

    is_node_function = True

    def __init__(
        self,
        fn,
        *,
        retries=UNSET,
        retry_delay_seconds=UNSET,
        timeout=UNSET,
        save_payloads=UNSET,
        auto_resolve=False,
        name=None,
        _alias=None,
    ):
        if not callable(fn):
            raise TypeError(f"@node expects a callable, got {fn!r}")
        if name is not None and (not isinstance(name, str) or not name):
            raise ValueError(f"name must be a non-empty string, got {name!r}")
        if not isinstance(auto_resolve, bool):
            raise ValueError(f"auto_resolve must be true or false, got {auto_resolve!r}")
        OptionChecks.validate_node_policy(
            retries, retry_delay_seconds, timeout, save_payloads
        )
        self.fn = fn
        self.retries = retries
        self.retry_delay_seconds = retry_delay_seconds
        self.timeout = timeout
        self.save_payloads = save_payloads
        self.auto_resolve = auto_resolve
        self.name = name or getattr(fn, "__name__", "node")
        functools.update_wrapper(self, fn, updated=())
        alias = _alias if _alias is not None else NodePickling.register_alias(fn, self.name)
        if alias is not None:
            self._pickle_alias = alias
        self.__node__ = self.name

    def __repr__(self):
        return (
            f"<NodeFunction {self.name} retries={self.retries} timeout={self.timeout} "
            f"auto_resolve={self.auto_resolve}>"
        )

    def __reduce__(self):
        return NodePickling.reduce_node_function(self)

    def __call__(self, *args, **kwargs):
        """Return the occurrence's lazy ``RecursiveFuture`` handle; the body never runs here.

        Outside an active graph the handle is a detached root that can seed
        ``FlowExecutor.construct``.  Inside a node body it registers one
        occurrence in the active graph and returns that handle.
        """
        if Context.in_process_worker():
            raise RuntimeError(
                "node calls inside a process worker are not supported: build the "
                "process-mode graph in the parent process"
            )
        ctx = Context.current_context()
        if ctx is None or ctx.graph is None:
            root = NodeResolver.build_root_node(self, args, kwargs)
            return root._future
        node = NodeResolver.submit_node(ctx.graph, self, args, kwargs, ctx)
        ctx.executor.on_submitted(node, ctx)
        return node._future

    def submit(self, *args, **kwargs):
        """Compatibility alias: add a node occurrence to the current flow graph."""
        if Context.in_process_worker():
            raise RuntimeError(
                "node.submit() inside a process worker is not supported: build the "
                "process-mode graph in the parent process"
            )
        ctx = Context.current_context()
        if ctx is None or ctx.graph is None:
            raise RuntimeError(
                "node.submit() requires an active flow graph: construct or run a flow first"
            )
        node = NodeResolver.submit_node(ctx.graph, self, args, kwargs, ctx)
        ctx.executor.on_submitted(node, ctx)
        return node._future

    @staticmethod
    def node(
        fn=None,
        *,
        retries=UNSET,
        retry_delay_seconds=UNSET,
        timeout=UNSET,
        save_payloads=UNSET,
        auto_resolve=False,
        name=None,
    ):
        """Decorate a function as a node: retry/backoff/timeout policy and auto_resolve."""
        if fn is None:
            return lambda f: NodeFunction(
                f,
                retries=retries,
                retry_delay_seconds=retry_delay_seconds,
                timeout=timeout,
                save_payloads=save_payloads,
                auto_resolve=auto_resolve,
                name=name,
            )
        return NodeFunction(
            fn,
            retries=retries,
            retry_delay_seconds=retry_delay_seconds,
            timeout=timeout,
            save_payloads=save_payloads,
            auto_resolve=auto_resolve,
            name=name,
        )


node = NodeFunction.node
