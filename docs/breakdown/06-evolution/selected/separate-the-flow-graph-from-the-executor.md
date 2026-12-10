---
id: IMP-040
type: imp
title: Separate the flow graph from the executor
summary: A flow graph value, a flow executor service, seven public names, and inspection examples
date: 2026-12-09
status: selected
---

# Separate the flow graph from the executor

## Purpose

The maintainer deciding how to cut the flow API uses this item to bound the graph/executor split; without it, the graph and the pool stay fused and the public surface keeps growing.

---

The flow API splits into a value and a service. `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier. `FlowExecutor` owns the default pool and operations; a caller may supply `pool=` or choose `process_workers=`. The graph is mutable state passed to the executor; the executor never stores it.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, ["c1", "c2"], plan=None)
    flow.resolve(graph)                 # auto_resolve frontier
    train = graph.find("train")
    flow.resolve(graph, train)          # transient, runs the closure
    flow.set_auto_resolve(graph, train)
    flow.override(graph, train, params={"epochs": 5})
    flow.resolve(graph)
    flow.export(graph, "inspection-plan.json")
    run = flow.run(graph)
```

The public surface is seven names: `@node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, and `RunLog`.

| Type | Public members |
|---|---|
| `FlowGraph` | `nodes`, `find`, `records`, `blocked`, `partial` |
| `FlowNode` | name, path, instance, `params`, `policy`, `auto_resolve`, `value`, `provisional` |
| `FlowExecutor` | construct, resolve, set_auto_resolve, override, reset, export, run |

`construct(node, *args, plan=None, **kwargs)` runs the root body when `plan` is `None` and rebuilds the graph from a plan otherwise; `plan` accepts a document or a path. `resolve(graph, node=None)` runs the declared `auto_resolve` frontier or the node's prerequisite closure, updates `value` and `provisional` in place, recomputes the frontier after fan-out, and writes no run log. `set_auto_resolve(graph, node)` marks only that node. `override(graph, node=None, params=..., policy=...)` targets the root or one node, invalidates that node and its descendants, and changes only settable values; `reset(graph, node=None)` restores the declared or base values and invalidates the same subtree. `export(graph, path=None, *, values=False)` returns a plan document or writes it; `values=False` is the no-value inspection plan with `auto_resolve`, and `values=True` keeps bound values for the run-configuration plan. The value-bearing plan keeps `flow-plan/2`; the inspection plan needs a schema version. `run(graph)` executes everything, ignores `auto_resolve`, clears provisional values, and writes a complete log. Executor keywords carry the run options and pools; `RunLog` keeps its reader methods. Plan comparison is not part of the API; exported plans are plain JSON for external tools. `find(name, path=None, instance=None)` selects one node by identity. `blocked` pairs each stopped node with its unresolved dependency; `partial` is true while any node lacks a value.

The old entry points leave the public surface: `execute_flow` becomes `construct` plus `run`, `plan_document` becomes `construct` plus `resolve`, `execute_plan` becomes `construct(..., plan=...)` plus `run`, and `apply_override` becomes `override`; `diff_plans` leaves without a replacement because exported plans are compared with external tools. `RunOptions` and `NodePolicy` become keyword options and `@node` or plan fields; `NodeIdentity` becomes a `FlowNode`. The graph substrate (`GraphFuture`, `GraphPool`) stays a separate low-level package.

## Use-case examples

Shared flow: `prepare` is cheap; `expand` is marked at inspection time; `train` and `evaluate` stay unexecuted.

```python
@node(auto_resolve=True)
def prepare(case):
    return {"case": case}

@node
def expand(limit, epochs=3):
    cases = [f"c{i}" for i in range(limit)]
    prepared = [prepare.submit(case) for case in cases]
    trained = [train.submit(item, epochs=epochs) for item in prepared]
    gathered = gather(trained)
    return [evaluate.submit(gathered)]

@node
def train(prepared, *, epochs=3):
    return fit(prepared, epochs)
@node
def evaluate(trained):
    return score(trained)
@node
def campaign(limit):
    return expand.submit(limit)

@node(auto_resolve=True)
def campaign_auto(limit):
    return expand.submit(limit)
```

**(Inspect a flow before a run) `CP-045`.** Construct and resolve the marked frontier. `prepare` values are provisional; `train` is unexecuted; `evaluate` waits on the gather, which waits on train.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.set_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    assert graph.find("prepare", instance=1).value == {"case": "c0"}
    assert graph.find("prepare", instance=1).provisional
    assert graph.partial
    assert any(n.name == "evaluate" for n, _ in graph.blocked)
```

**(Control what an inspection may execute) `CP-049`.** Mark one cheap body; open one chosen node. Other bodies stay unexecuted.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.set_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    flow.resolve(graph, graph.find("train", instance=1))
    # train 1 resolves; the gather still waits for train 2, so evaluate stays blocked.
    assert any(n.name == "evaluate" for n, _ in graph.blocked)
```

**(Re-inspect a flow with new parameters) `CP-051`.** Override the fan-out parameter; the old children are invalidated and the new fan-out is resolved. Reset restores the declared limit.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign_auto, 2)
    flow.resolve(graph)
    flow.override(graph, expand, params={"limit": 3})
    flow.resolve(graph, expand)
    flow.resolve(graph)
    assert len([n for n in graph.nodes if n.name == "train"]) == 3
    flow.reset(graph, expand)
    flow.resolve(graph, expand)
    flow.resolve(graph)
    assert len([n for n in graph.nodes if n.name == "train"]) == 2
```

**(Save and load an inspection plan) `CP-055`.** Export carries scope, parameters, and policy, not values; loading reconstructs the graph, and a run executes every node.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.set_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    plan = flow.export(graph)
    assert all("value" not in param for node in plan["nodes"] for param in node["params"])
    assert any(node["auto_resolve"] for node in plan["nodes"])
    loaded = flow.construct(campaign, plan=plan)
    flow.resolve(loaded)
    run = flow.run(loaded)
```

**Coverage — execution and audit.** Covers `CP-016`..`CP-020`, `CP-027`, `CP-029`; composites remain ordinary `@node` bodies (`CP-030`).

```python
with FlowExecutor(max_workers=4, log="runs", fixed_clock=True) as flow:
    graph = flow.construct(campaign, 2)
    run = flow.run(graph)
    summary = RunLog.summarize(RunLog.records(run.log))
```

**Coverage — planning and plan edit.** Value-bearing export feeds the plan helpers for manifest, override, and `plan.json` (`CP-031`..`CP-034`). Plan comparison is external, so `CP-035` leaves this API.

```python
with FlowExecutor() as flow:
    graph = flow.construct(campaign, 2)
    before = flow.export(graph, values=True)
    expand = graph.find("expand")
    flow.override(graph, expand, params={"limit": 3})
    after = flow.export(graph, values=True)
    # before and after are plain plan documents; compare them with external tools.
```

**Coverage — pools.** Shared and process pools stay executor options (`CP-021`..`CP-023`); the pool classes stay in the graph package.

```python
with FlowExecutor(pool=shared_pool) as flow:
    run = flow.run(flow.construct(campaign, 2))

with FlowExecutor(process_workers=2) as flow:
    run = flow.run(flow.construct(campaign, 2))
```

**Coverage — adapters.** Loading, selection, project root, and cancel stay outside the graph (`CP-028`).

```python
headless = run_flow(project / "flows.py", flow_name="campaign", cwd=project, plan_only=True)
# GUI cancel: await jobs.cancel(job_id)
```

Acceptance: the examples above run end to end; export reproduces the scope; `override` changes a settable parameter and `reset` restores it; `run()` writes a complete log and reuses no provisional value; only seven names are public.

Open: whether `FlowNode.children` is needed.
