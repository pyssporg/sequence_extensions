---
id: IMP-040
type: imp
title: Separate the flow graph from the executor
summary: A flow graph value, a flow executor service, seven public names, a graph-only plan, cooperative run cancellation, and external comparison
date: 2026-12-09
status: selected
---

# Separate the flow graph from the executor

## Purpose

The maintainer deciding how to cut the flow API uses this item to bound the graph/executor split; without it, the graph and the pool stay fused and the public surface keeps growing.

---

The flow API splits into a value and a service. `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier. `FlowExecutor` owns the default pool, operations, and the run-cancellation contract; a caller may supply `pool=` or choose `process_workers=`. The graph is mutable state passed to the executor; the executor never stores it.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, ["c1", "c2"], plan=None)
    flow.resolve(graph)  # auto_resolve frontier
    train = graph.find("train")
    flow.resolve(graph, train)  # transient, runs the closure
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
| `FlowNode` | name, path, instance, params, policy, auto_resolve, value, provisional, children |
| `FlowExecutor` | construct, resolve, set_auto_resolve, override, reset, export, run(cancel=...) |
| `RunLog` | `records`, `filter`, `summarize` |

The executor carries seven operations:

- `construct(node, *args, plan=None, **kwargs)` runs the root body when `plan`
  is `None`; otherwise it rebuilds the graph from a plan document or path,
  validates that document against the published JSON Schema, and rejects an
  unknown input, node, or setting before execution.
- `resolve(graph, node=None)` runs the `auto_resolve` frontier, or one node's
  prerequisite closure, updates `value` and `provisional` in place, recomputes
  after fan-out, and writes no run log.
- `set_auto_resolve(graph, node)` marks only that node.
- `override(graph, node, params=..., policy=...)` targets one node by identity,
  or the root when `node` is `None`, and invalidates that node and its
  descendants. A bare name is not a target. A parameter the code bound
  explicitly is read-only with its reason, so an override naming it is refused
  before the run, never dropped.
- `reset(graph, node)` restores declared or base values and invalidates the
  same subtree.
- `export(graph, path=None, *, values=False)` returns or writes the inspection
  plan, the same document with values omitted; `values=True` keeps the bound
  values for the run-configuration plan.
- `run(graph, *, cancel=None)` executes everything, ignores `auto_resolve`,
  clears provisional values, and writes a complete log. `cancel` is a
  caller-owned `threading.Event`; the executor keeps no active-run registry, a
  requested cancel returns a `Run` with `status="cancelled"` and does not raise,
  a running body is not preempted, and `CP-056` owns the stop/retry/skip/drop
  detail.

Both exports carry `flow-plan/3`, a graph document: root input values, per-node
parameters and policy, and `auto_resolve`; no executor setting. `value` is
optional, so the inspection plan is the same document with it omitted. Every
settable parameter appears with its type, required flag, and default; a value
supplied by another step is not settable.

Executor keywords carry the execution settings — `pool`, `max_workers`,
`process_workers`, `log`, `summary`, `fixed_clock`, `name`. Precedence is an
explicit value in code, then plan policy, then an `@node` keyword, then the
built-in default.

Plan and run comparison are external: plans and run logs are plain JSON, and
`RunLog` ships no comparison member. `find(...)` selects a node by identity;
`blocked` pairs stopped nodes with unresolved dependencies; `partial` is true
while any node lacks a value; `children` returns a node's direct dependents by
identity — the nodes whose arguments hold its value, the forward complement to
`blocked`.

The old entry points leave the public surface:

| Leaves | Replacement |
|---|---|
| `execute_flow` | `construct` plus `run` |
| `plan_document` | `construct` plus `resolve` |
| `execute_plan` | `construct(..., plan=...)` plus `run` |
| `apply_override` | `override` |
| `diff_plans` | none; exported plans are compared with external tools |
| `plan_manifest` | none; the no-value `export` is the plan |
| `RunOptions`, `NodePolicy` | `FlowExecutor` keywords, `@node` keywords, plan fields |
| `NodeIdentity` | `FlowNode` |

The graph substrate (`GraphFuture`, `GraphPool`) stays a separate low-level
package.

## Use-case examples

Shared flow: `prepare` is cheap; `expand` is marked; `train`/`evaluate` stay unexecuted.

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

**(Inspect a flow before a run) `CP-045`.** Construct and resolve the marked frontier; `prepare` is provisional, `train` unexecuted, and `evaluate` waits on the gather.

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

**(Re-inspect a flow with new parameters) `CP-051`.** Override the fan-out parameter; old children invalidate and the new fan-out resolves. Reset restores the declared limit.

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

**(Save and load an inspection plan) `CP-055`.** Export carries scope, parameters, and policy, not values; loading reconstructs for a full run.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.set_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    plan = flow.export(graph)
    assert plan["schema"] == "flow-plan/3"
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

**Coverage — cancellation.** `CP-056` covers cooperative run cancellation.

```python
import threading

stop = threading.Event()
with FlowExecutor(max_workers=2) as flow:
    graph = flow.construct(campaign, 2)
    # another thread or a signal handler calls stop.set()
    run = flow.run(graph, cancel=stop)
```

**Coverage — planning and plan edit.** The value-bearing export is the plan: it lists every settable input and feeds the override and `plan.json` (`CP-031`, `CP-033`, `CP-034`); plan comparison is external (`CP-035`).

```python
with FlowExecutor() as flow:
    graph = flow.construct(campaign, 2)
    before = flow.export(graph, values=True)
    expand = graph.find("expand")
    flow.override(graph, expand, params={"limit": 3})
    after = flow.export(graph, values=True)
    # before and after are plain plan documents; compare them with external tools.
```

**Coverage — pools.** Shared and process pools stay executor options (`CP-021`..`CP-023`); the shared thread pool stays a graph type, while the process-dispatch pool lives in `flow` (`DR-008`). This corrects the earlier placement claim and resolves the conflict with `DR-008` (accepted 2026-10-14): process dispatch carries flow-only concerns, so its pool belongs in `flow`.

```python
with FlowExecutor(pool=shared_pool) as flow:
    run = flow.run(flow.construct(campaign, 2))

with FlowExecutor(process_workers=2) as flow:
    run = flow.run(flow.construct(campaign, 2))
```

**Coverage — application boundaries.** The headless run API is a public application surface, not core: `run_flow` and its helpers are the minimal one-call path for a host program (Run a flow from a host program) `CP-057`. `flow-runner` (`CP-028`) and the GUI are richer applications — selection flags, preview, plan editing, job control — so they build on the core, not on the headless unit. The GUI owns hard termination; `FlowExecutor` owns cancellation (`CP-056`); none belongs to `FlowGraph`.

```python
headless = run_flow(project / "flows.py", flow_name="campaign", cwd=project, plan_only=True)
# GUI cancel: await jobs.cancel(job_id)
```

Acceptance: examples run end to end; export reproduces the scope, names `flow-plan/3`, and carries no executor setting; `override` changes a settable parameter and `reset` restores it; `run()` writes a complete log and reuses no provisional value; cancel writes a complete `cancelled` log and affects only that run; only seven names are public, and neither plan nor run comparison is.
