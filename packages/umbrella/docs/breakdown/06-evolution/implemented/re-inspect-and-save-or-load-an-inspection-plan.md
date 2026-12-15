---
id: IMP-047
type: imp
title: Re-inspect and save or load an inspection plan
summary: Examples that override and reset a fan-out parameter and round-trip an inspection plan
date: 2026-12-15
status: implemented
---

# Re-inspect and save or load an inspection plan

## Purpose

The user or maintainer checking parameter edits and plan round-trips uses this item to see re-inspection and save-or-load examples; without it, the override, reset, and plan-loading contract loses its worked examples.

---

To re-inspect a flow with new parameters, override the fan-out parameter; old children invalidate and the new fan-out resolves, and reset restores the declared limit. Both examples use the shared campaign definitions, so the fan-out count and the exported plan can be checked directly against the graph.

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

To save and load an inspection plan, export carries scope, parameters, and policy, not values; loading reconstructs for a full run.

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
