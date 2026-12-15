"""The plan pass: pre-execution DAG discovery.

``plan_document`` runs a composite body under a claim-only bind
(``GraphPool.bind(..., dispatch=False)``): edges and nodes are recorded,
nothing is scheduled, and the result is the ``flow-plan/2`` document — the
same graph a real run would execute, nothing run, no run log written.
"""

from __future__ import annotations

import inspect

from sequence_extensions.futures.graph_future import GraphPool

from .._config.context import (
    RunContext,
    current_run,
    execution_scope,
    in_process_worker,
)
from .._config.options import RunOptions
from .._execution.node import NodeFunction


# ---------------------------------------------------------------- #
# Plan pass (pre-execution DAG discovery)
# ---------------------------------------------------------------- #
def _plan_entry_guards(node, options):
    """The shared plan-pass guards; returns the resolved options."""
    if not isinstance(node, NodeFunction):
        raise TypeError(f"plan_document() expects a @node function, got {node!r}")
    if options is None:
        options = RunOptions()
    if not isinstance(options, RunOptions):
        raise TypeError(f"options must be RunOptions or None, got {options!r}")
    if in_process_worker():
        raise RuntimeError("plan_document() inside a process worker is not supported")
    if current_run() is not None:
        raise RuntimeError("plan_document() is a top-level entry point")
    return options.resolve(node.name)


def _in_plan_scope(node, args, kwargs, resolved, build):
    """Run the root body under a claim-only pool; ``build(result)`` inside the scope.

    The pool is a plain ``GraphPool``; ``planning=True`` makes every submit
    bind claim-only, so edges and nodes are recorded and nothing is scheduled.
    The build runs inside the execution scope so policy resolution
    (``_effective_policy``) sees the plan's ``RunOptions`` node defaults.
    """
    pool = GraphPool(max_workers=None)
    ctx = RunContext(
        run_id=f"{resolved.name}-plan",
        node_name=resolved.name,
        runlog=None,
        pool=pool,
        options=resolved,
        planning=True,
    )
    # Mirror a real root attempt: its body runs with the root name already on
    # the path, so submitted-node paths and identities match a real run.
    with execution_scope(
        ctx=ctx,
        path=(resolved.name,),
        attempt=None,
        token=None,
        run_token=None,
        worker=False,
        process_worker=False,
        in_body=True,
    ):
        result = node.fn(*args, **kwargs)
        return build(result)


def _node_function(gf) -> NodeFunction | None:
    """Recover the ``NodeFunction`` behind a submitted ``FlowFuture``.

    ``submit()`` wraps the node in a ``_runner`` closure that captures the
    ``NodeFunction`` as ``self``; a ``gather`` node's ``_collect_structural``
    has no node behind it and returns ``None``.
    """
    fn = gf.function
    for cell in getattr(fn, "__closure__", None) or ():
        if isinstance(cell.cell_contents, NodeFunction):
            return cell.cell_contents
    return None


def _argument_name_map(nf: NodeFunction) -> dict[int, str]:
    """Positional index -> parameter name for a node's plain arguments."""
    try:
        sig = inspect.signature(nf.fn)
    except (TypeError, ValueError):
        return {}
    names = {}
    position = 0
    for name, p in sig.parameters.items():
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD):
            names[position] = name
            position += 1
    return names
