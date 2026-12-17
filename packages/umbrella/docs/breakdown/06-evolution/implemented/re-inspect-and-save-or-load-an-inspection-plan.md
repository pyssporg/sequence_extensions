---
id: IMP-047
type: imp
title: Re-inspect a flow with new parameters
summary: Example that overrides and resets a fan-out parameter and checks the fan-out count
date: 2026-12-15
status: implemented
---

# Re-inspect a flow with new parameters

## Purpose

The user or maintainer checking parameter edits uses this item to see the override and reset re-inspection example; without it, the parameter-edit contract loses its worked example.

---

To re-inspect a flow with new parameters, override the fan-out parameter; old children invalidate and the new fan-out resolves, and reset restores the declared limit. The graph starts from the shared campaign definitions in (Shared flow campaign graph definitions) `IMP-045`, so the fan-out count can be checked directly against the graph. The example constructs `campaign_auto` at limit 2, overrides `expand` to limit 3 and resolves to 3 `train` nodes, then resets `expand` and resolves back to 2 `train` nodes.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign_auto, 2)
    flow.resolve(graph)
    flow.override(graph, expand, params={"limit": 3})
    flow.resolve(graph, expand)
    flow.resolve(graph)
    assert len([n for n in graph.nodes if n.name == "train"]) == 3
    flow.reset_overrides(graph, expand)
    flow.resolve(graph, expand)
    flow.resolve(graph)
    assert len([n for n in graph.nodes if n.name == "train"]) == 2
```
