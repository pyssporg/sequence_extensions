"""FlowExecutor, Run re-export, and the top-level graph operations."""

from __future__ import annotations

import threading
from pathlib import Path

from sequence_extensions.futures import RecursivePool, validate

from .config.context import Context
from .config.options import (
    DEFAULT_LOG_DIR,
    DEFAULT_MAX_WORKERS,
    OptionChecks,
)
from .execution.node_future import NodeFuture
from .execution.session import OperationSession, ResolveSession, RunSession
from .graph import FlowGraph
from .occurrences import occurrence_of
from .planning.binding import StructuralBinding
from .planning.document import PlanDocument
from .planning.resolution import NodeResolver, PlanError
from .run import Run, RunStatus

__all__ = ["FlowExecutor", "Run", "RunStatus"]


class FlowExecutor:
    """The flow executor: graph operations, default pool, and run lifecycle."""

    def __init__(
        self,
        *,
        pool=None,
        max_workers=DEFAULT_MAX_WORKERS,
        process_workers=None,
        log=DEFAULT_LOG_DIR,
        fixed_clock=False,
        name=None,
    ):
        if pool is not None:
            if not isinstance(pool, RecursivePool):
                raise ValueError(f"pool must be a RecursivePool or None, got {pool!r}")
            if process_workers is not None:
                raise ValueError("choose either pool= or process_workers=, not both")
        OptionChecks.check_int(max_workers, "max_workers", minimum=1)
        if process_workers is not None:
            OptionChecks.check_int(process_workers, "process_workers", minimum=1)
        if log == "":
            log = None
        if log is not None and not isinstance(log, (str, Path)):
            raise ValueError(f"log must be a directory path, None, or '', got {log!r}")
        OptionChecks.check_bool(fixed_clock, "fixed_clock")
        if name is not None:
            OptionChecks.check_str(name, "name")
        self.pool = pool
        self.max_workers = max_workers
        self.process_workers = process_workers
        self.log = log
        self.fixed_clock = fixed_clock
        self.name = name
        self._owned_pool = None

    # ------------------------------------------------------------ #
    # Context manager
    # ------------------------------------------------------------ #
    def __enter__(self):
        self.ensure_pool()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close_owned_pool()
        return None

    def ensure_pool(self):
        if self.pool is not None:
            return self.pool
        if self._owned_pool is None:
            workers = self.process_workers if self.process_workers is not None else self.max_workers
            self._owned_pool = RecursivePool(max_workers=workers)
        return self._owned_pool

    def close_owned_pool(self):
        if self._owned_pool is not None:
            self._owned_pool.close()
            self._owned_pool = None

    def on_submitted(self, node, ctx):
        session = getattr(ctx, "session", None)
        if session is not None:
            session.on_submitted(node)

    # ------------------------------------------------------------ #
    # construct
    # ------------------------------------------------------------ #
    def _expand_construct_root(self, graph, root, nf, args, kwargs):
        operation = OperationSession(
            self,
            graph,
            mode="construct",
            run_id=f"{root.name}-construct",
            node_name=root.name,
        )
        ctx = operation.ctx
        root._construct_return_refs = ()
        try:
            with Context.frame_scope():
                with Context.execution_scope(
                    ctx=ctx,
                    path=root.path,
                    node=root,
                    attempt=None,
                    process_worker=False,
                    in_body=True,
                ):
                    result = nf.fn(*args, **kwargs)
        except PlanError:
            raise
        except Exception:
            pass
        else:
            from .execution.gather import Gather

            root._structural_expanded = True
            returned = occurrence_of(result)
            root._construct_return_refs = (returned,) if returned is not None else ()
            root._structural_unsupported_return = returned is None and Gather.contains_dependency(
                result
            )
        FlowExecutor._validate_graph(graph)
        return graph

    def lazy_root(self, node, *args, plan=None, **kwargs):
        """Return a detached lazy root handle for a ``@node`` function."""
        if not getattr(node, "is_node_function", False):
            raise TypeError(f"lazy_root() expects a @node function, got {node!r}")
        if Context.current_context() is not None:
            raise RuntimeError(
                "lazy_root() is a top-level operation; a node body composes nodes "
                "by calling them and returning a handle"
            )
        if Context.in_process_worker():
            raise RuntimeError("lazy_root() inside a process worker is not supported")
        if plan is not None:
            if args or kwargs:
                raise ValueError("lazy_root() with plan= gets its root inputs from the plan")
            document = PlanDocument.load_plan_document(plan)
            PlanDocument.decode_plan(document)
        handle = node(*args, **kwargs)
        if occurrence_of(handle) is None:
            raise TypeError(f"node call from {node!r} did not return a lazy node handle")
        return handle

    def construct(self, node, *, plan=None, expand=False):
        """Build and validate a graph from a detached lazy root handle."""
        root = occurrence_of(node)
        if root is None:
            raise TypeError(
                f"construct() expects a lazy node handle, got {node!r}; call the "
                "@node function or FlowExecutor.lazy_root() first"
            )
        if Context.current_context() is not None:
            raise RuntimeError(
                "construct() is a top-level operation; a node body composes nodes "
                "by calling them and returning a handle"
            )
        if Context.in_process_worker():
            raise RuntimeError("construct() inside a process worker is not supported")
        if root.graph is not None:
            raise ValueError("construct() expects a detached FlowNode root")
        nf = root._function
        if nf is None or not getattr(nf, "is_node_function", False):
            raise TypeError(f"FlowNode root {node!r} has no @node function")
        if plan is not None:
            document = PlanDocument.load_plan_document(plan)
            decoded = PlanDocument.decode_plan(document)
            graph = FlowGraph(root)
            root.graph = graph
            StructuralBinding.restore(graph, root, decoded, document)
            if expand:
                self.resolve(graph)
            return graph
        root_args, root_kwargs = root._call_args, root._call_kwargs
        graph = FlowGraph(root)
        root.graph = graph
        NodeFuture.sync(root, force=True)
        if expand and root.auto_resolve:
            return self._expand_construct_root(graph, root, nf, root_args, root_kwargs)
        FlowExecutor._validate_graph(graph)
        return graph

    @staticmethod
    def _validate_graph(graph):
        validate(graph.nodes, lambda current: current.argument_deps())

    # ------------------------------------------------------------ #
    # resolve / enable_auto_resolve
    # ------------------------------------------------------------ #
    def resolve(self, graph, node=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"resolve() expects a FlowGraph, got {graph!r}")
        if graph._decoded_document is not None:
            session, target, replayed = StructuralBinding.synchronize(self, graph, node)
            if session is not None:
                if not replayed:
                    session._evaluate(target, set())
                return session._snapshot()
        FlowExecutor._validate_graph(graph)
        return ResolveSession(self, graph).resolve(node)

    def enable_auto_resolve(self, graph, node):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"enable_auto_resolve() expects a FlowGraph, got {graph!r}")
        target = graph.lookup_target_node(node)
        target.auto_resolve = True
        StructuralBinding.record_override(graph, target, auto_resolve=True)
        return target

    # ------------------------------------------------------------ #
    # override / reset_overrides
    # ------------------------------------------------------------ #
    def override(self, graph, node, *, params=None, policy=None, auto_resolve=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"override() expects a FlowGraph, got {graph!r}")
        target = graph.lookup_target_node(node)
        if graph._decoded_document is None:
            NodeResolver.override(
                graph,
                target,
                params=params,
                policy=policy,
                auto_resolve=auto_resolve,
            )
        StructuralBinding.record_override(
            graph, target, params=params, policy=policy, auto_resolve=auto_resolve
        )
        return target

    def reset_overrides(self, graph, node):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"reset_overrides() expects a FlowGraph, got {graph!r}")
        target = graph.lookup_target_node(node)
        if graph._decoded_document is None:
            NodeResolver.reset_overrides(graph, target)
        StructuralBinding.reset_override(graph, target)
        return target

    # ------------------------------------------------------------ #
    # export_plan
    # ------------------------------------------------------------ #
    def export_plan(self, graph, path=None):
        """Export the current override/exploration document."""
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"export_plan() expects a FlowGraph, got {graph!r}")
        document = StructuralBinding.export_document(graph)
        if path is not None:
            PlanDocument.write_plan_document(document, path)
        return document

    # ------------------------------------------------------------ #
    # run
    # ------------------------------------------------------------ #
    def run(self, graph, *, cancel=None):
        if not isinstance(graph, FlowGraph):
            raise TypeError(f"run() expects a FlowGraph, got {graph!r}")
        if cancel is not None and not isinstance(cancel, threading.Event):
            raise ValueError(f"cancel must be a threading.Event or None, got {cancel!r}")
        if graph._decoded_document is not None:
            StructuralBinding.synchronize(self, graph, execute=True)
        FlowExecutor._validate_graph(graph)
        if Context.current_context() is not None:
            raise RuntimeError("run() is a top-level operation")
        if Context.in_process_worker():
            raise RuntimeError("run() inside a process worker is not supported")
        if not graph._run_lock.acquire(blocking=False):
            raise RuntimeError("run() is already active for this graph")
        try:
            return RunSession(self, graph, cancel=cancel).run()
        except BaseException as exc:
            try:
                exc.plan = self.export_plan(graph)
            except BaseException:
                pass
            raise
        finally:
            graph._run_lock.release()
