---
id: IMP-040
type: imp
title: Separate the flow graph from the executor
summary: A flow graph value, a flow executor service, and seven public names
date: 2026-12-09
status: selected
---

# Separate the flow graph from the executor

## Purpose

The maintainer deciding how to cut the flow API uses this item to bound the graph/executor split; without it, the graph and the pool stay fused and the public surface keeps growing.

---

The flow API splits into a value and a service. `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier. `FlowExecutor` owns the pool and the operations. The graph is mutable state passed to the executor; the executor never stores it.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, ["c1", "c2"], plan=None)
    flow.resolve(graph)                 # auto_resolve frontier
    train = graph.find("train")
    flow.resolve(graph, train)          # transient, runs the closure
    flow.set_auto_resolve(graph, train)
    flow.override(graph, train, params={"epochs": 5})
    flow.resolve(graph)
    flow.export(graph, "baseline.json")
    run = flow.run(graph)
```

The public surface is seven names: `@node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, and `RunLog`.

| Type | Public members |
|---|---|
| `FlowGraph` | `nodes`, `find`, `records`, `blocked` |
| `FlowNode` | `name`, `path`, `instance`, `params`, `policy`, `auto_resolve` |
| `FlowExecutor` | construct, resolve, set_auto_resolve, override, reset, export, run |

`construct(node, *args, plan=None, **kwargs)` runs the root body and returns the graph; `plan` accepts a document or a path. `resolve(graph, node=None)` runs the declared `auto_resolve` frontier or the node's prerequisite closure, updates the graph in place, and returns it. `set_auto_resolve(graph, node)` marks the node and its prerequisites. `override(graph, node, params=...)` changes only settable parameters; `reset(graph, node=None)` restores the declared or base values. `export(graph, path=None)` writes the plan without resolved values. `run(graph)` executes everything, ignores `auto_resolve`, and returns `Run`.

The old entry points leave the public surface: `execute_flow` becomes `construct` plus `run`, `plan_document` becomes `construct` plus `resolve`, `execute_plan` becomes `construct(..., plan=...)` plus `run`, and `apply_override` becomes `override`. `RunOptions` and `NodePolicy` become keyword options and `@node` or plan fields; `NodeIdentity` becomes a `FlowNode`. The graph substrate (`GraphFuture`, `GraphPool`) stays a separate low-level package.

Acceptance: the sequence above runs end to end; the exported plan reproduces the scope; `override` changes a settable parameter and `reset` restores it; `run()` writes a complete log and reuses no provisional value; only the seven names are public.

Open: whether `FlowNode.children` is needed.
