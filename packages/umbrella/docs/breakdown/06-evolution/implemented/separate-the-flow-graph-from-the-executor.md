---
id: IMP-040
type: imp
title: Separate the flow graph from the executor
summary: A flow graph value, a flow executor service, seven public names, a graph-only plan, cooperative run cancellation, and external comparison
date: 2026-12-09
status: implemented
---

# Separate the flow graph from the executor

## Purpose

The maintainer deciding how to cut the flow API uses this item to bound the graph/executor split; without it, the graph and the pool stay fused and the public surface keeps growing.

---

The flow API splits into a value and a service. `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier. `FlowExecutor` owns the default pool, operations, and the run-cancellation contract; a caller may supply `pool=`, set `max_workers=`, or choose `process_workers=` for process-backed attempts. The graph is mutable state passed to the executor; the executor never stores it.

A worked example that constructs, resolves, overrides, exports, and runs a graph sits in (Flow graph and executor split example) `IMP-054`.

The public surface is seven names: `@node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, and `RunLog`.

| Type | Public members |
|---|---|
| `FlowGraph` | `nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes` |
| `FlowNode` | name, path, instance, params, policy, auto_resolve, value, provisional, dependents |
| `FlowExecutor` | construct, resolve, enable_auto_resolve, override, reset_overrides, export_plan, run(cancel=...) |
| `RunLog` | `records`, `filter`, `summarize` |

The futures library (`sequence_extensions.futures`: `RecursiveFuture`, `RecursivePool`, `ProcessFuture`, and the generic mechanics) stays a separate low-level package. The executor's seven operations and cancellation contract, the plan document and exports, and the worked examples live in the companion implemented items in this folder.

Acceptance: examples run end to end; export reproduces the scope, names `flow-plan/3`, and carries no executor setting; `override` changes a settable parameter and `reset_overrides` restores it; `run()` writes a complete log and reuses no provisional value; cancel writes a complete `cancelled` log and affects only that run; only seven names are public, and neither plan nor run comparison is.
