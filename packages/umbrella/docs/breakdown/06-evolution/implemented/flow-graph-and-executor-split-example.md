---
id: IMP-054
type: imp
title: Flow graph and executor split example
summary: Worked example that constructs, resolves, overrides, exports, and runs a flow graph through the executor
date: 2026-12-15
status: implemented
---

# Flow graph and executor split example

## Purpose

The maintainer verifying the graph/executor split uses this item to see the worked construct, resolve, override, export, and run example; without it, the split has no end-to-end worked example.

---

The worked example constructs a flow with `max_workers=1` and `plan=None`, resolves the `auto_resolve` frontier, finds `train`, and resolves it as a transient closure. The graph starts from the shared campaign definitions in (Shared flow campaign graph definitions) `IMP-045`. It then marks `train` with `enable_auto_resolve`, overrides `epochs` to 5, resolves the graph, exports `inspection-plan.json`, and runs the graph. The export writes `inspection-plan.json`, and the final `run` executes the graph after the `epochs` override.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, ["c1", "c2"], plan=None)
    flow.resolve(graph)  # auto_resolve frontier
    train = graph.find("train")
    flow.resolve(graph, train)  # transient, runs the closure
    flow.enable_auto_resolve(graph, train)
    flow.override(graph, train, params={"epochs": 5})
    flow.resolve(graph)
    flow.export_plan(graph, "inspection-plan.json")
    run = flow.run(graph)
```
