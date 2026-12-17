"""``@node`` and :class:`NodeFunction`: decoration, policy, submit."""

from __future__ import annotations

import functools

from ..config.context import Context
from ..config.options import UNSET, OptionChecks
from .pickle import NodePickling


class NodeFunction:
    """The callable ``@node`` returns, with ``.submit()`` for graph work."""

    is_node_function = True

    def __init__(
        self,
        fn,
        *,
        retries=UNSET,
        retry_delay_seconds=UNSET,
        timeout=UNSET,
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
        OptionChecks.validate_node_policy(retries, retry_delay_seconds, timeout)
        self.fn = fn
        self.retries = retries
        self.retry_delay_seconds = retry_delay_seconds
        self.timeout = timeout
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
        from .direct import Direct

        return Direct.run_direct_node(self, args, kwargs)

    def submit(self, *args, **kwargs):
        """Add a node occurrence to the current flow graph."""
        ctx = Context.current_context()
        if Context.in_process_worker():
            raise RuntimeError(
                "node.submit() inside a process worker is not supported: build the "
                "process-mode graph in the parent process"
            )
        if ctx is None or ctx.graph is None:
            raise RuntimeError(
                "node.submit() requires an active flow graph: construct or run a flow first"
            )
        node = ctx.graph.submit_node(self, args, kwargs, ctx)
        ctx.executor.on_submitted(node, ctx)
        return node

    @staticmethod
    def node(
        fn=None,
        *,
        retries=UNSET,
        retry_delay_seconds=UNSET,
        timeout=UNSET,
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
                auto_resolve=auto_resolve,
                name=name,
            )
        return NodeFunction(
            fn,
            retries=retries,
            retry_delay_seconds=retry_delay_seconds,
            timeout=timeout,
            auto_resolve=auto_resolve,
            name=name,
        )


node = NodeFunction.node
