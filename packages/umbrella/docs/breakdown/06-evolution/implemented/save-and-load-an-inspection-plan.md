---
id: IMP-053
type: imp
title: Save and load an inspection plan
summary: Example that exports, checks, and reloads an inspection plan for a full run
date: 2026-12-15
status: implemented
---

# Save and load an inspection plan

## Purpose

The user or maintainer checking plan round-trips uses this item to see the export, check, and load example; without it, the plan-loading contract loses its worked example.

---

To save and load an inspection plan, export carries scope, parameters, and policy, not values; loading reconstructs for a full run. The graph starts from the shared campaign definitions in (Shared flow campaign graph definitions) `IMP-045`. The example resolves the marked frontier, exports the plan, checks the `flow-plan/3` schema, asserts no parameter carries a `value` and one node has `auto_resolve`, then constructs from the plan, resolves it, and runs it.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.enable_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    plan = flow.export_plan(graph)
    assert plan["schema"] == "flow-plan/3"
    assert all("value" not in param for node in plan["nodes"] for param in node["params"])
    assert any(node["auto_resolve"] for node in plan["nodes"])
    loaded = flow.construct(campaign, plan=plan)
    flow.resolve(loaded)
    run = flow.run(loaded)
```
