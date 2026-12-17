---
id: IMP-046
type: imp
title: Inspect a flow before a run
summary: Example that resolves a marked inspection frontier before any run log is written
date: 2026-12-15
status: implemented
---

# Inspect a flow before a run

## Purpose

The user or maintainer checking pre-run inspection behavior uses this item to see how a marked frontier is resolved; without it, the inspection example is lost.

---

To inspect a flow before a run, construct and resolve the marked frontier; `prepare` is provisional, `train` is unexecuted, and `evaluate` waits on the gather. The graph starts from the shared campaign definitions in (Shared flow campaign graph definitions) `IMP-045`, and the marked frontier is resolved before any run log is written. The example sets `auto_resolve` on `expand`, resolves, and asserts that `prepare` instance 1 has value `{"case": "c0"}` and is provisional, that `graph.has_unresolved_nodes` is true, and that any blocked node named `evaluate` waits on the gather.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.enable_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    assert graph.find("prepare", instance=1).value == {"case": "c0"}
    assert graph.find("prepare", instance=1).provisional
    assert graph.has_unresolved_nodes
    assert any(n.name == "evaluate" for n, _ in graph.blocked_frontier)
```
