---
id: IMP-043
type: imp
title: Flow executor operations and cancellation
summary: The seven FlowExecutor operations, their contracts, and cooperative run cancellation
date: 2026-12-15
status: implemented
---

# Flow executor operations and cancellation

## Purpose

The flow maintainer calling or changing executor behavior uses this item to see the seven executor operations and the cancellation contract; without it, resolve, override, export, run, and cancel semantics live only in code.

---

The executor carries seven operations:

- `construct(node, *args, plan=None, **kwargs)` runs the root body when `plan` is `None`; otherwise it rebuilds the graph from a plan document or path, validates that document against the published JSON Schema, and rejects an unknown input, node, parameter, or setting before execution.
- `resolve(graph, node=None)` runs the `auto_resolve` frontier, or one node's prerequisite closure, updates `value` and `provisional` in place, recomputes after fan-out, and writes no run log.
- `enable_auto_resolve(graph, node)` marks only that node.
- `override(graph, node, params=..., policy=...)` targets one node by `FlowNode` identity, a uniquely matching `@node` function, or the root when `node` is `None`, and invalidates that node and its descendants. A bare name is not a target. A parameter the code bound explicitly is read-only with its reason, so an override naming it is refused before the run, never dropped.
- `reset_overrides(graph, node)` restores declared or base values and invalidates the same subtree.
- `export_plan(graph, path=None, *, values=False)` returns or writes the inspection plan, the same document with per-node parameter values omitted; `values=True` keeps the bound values for the run-configuration plan. Root input values remain in both exports.
- `run(graph, *, cancel=None)` executes everything, ignores `auto_resolve`, clears provisional values, and writes a complete log. `cancel` is a caller-owned `threading.Event`; the executor keeps no active-run registry, a requested cancel returns a `Run` with `status="cancelled"` and does not raise. Cancellation calls `RecursiveFuture.cancel()` on the run's pending and running futures: a pending node is cancelled before dispatch, a running process child is killed, a running thread attempt is cancelled immediately with its late result discarded and no further retry runs, and dependents cancel through the normal dependency cascade. Cooperative run cancellation owns the stop, retry, skip, and drop detail.
