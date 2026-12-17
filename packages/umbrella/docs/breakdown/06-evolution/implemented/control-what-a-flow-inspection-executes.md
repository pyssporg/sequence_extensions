---
id: IMP-052
type: imp
title: Control what a flow inspection executes
summary: Example that opens one chosen node while other bodies stay unexecuted
date: 2026-12-15
status: implemented
---

# Control what a flow inspection executes

## Purpose

The user or maintainer checking inspection control uses this item to see how one chosen node is opened while other bodies stay unexecuted; without it, the control example is lost.

---

To control what an inspection may execute, mark one cheap body and open one chosen node; other bodies stay unexecuted. The graph starts from the shared campaign definitions in (Shared flow campaign graph definitions) `IMP-045`, and the marked frontier is resolved before any run log is written. The example resolves the marked frontier, calls `resolve(graph, graph.find("train", instance=1))` to open train instance 1, and asserts that any blocked node named `evaluate` stays blocked because the gather still waits for train 2.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.enable_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    flow.resolve(
        graph, graph.find("train", instance=1)
    )  # train 1 resolves; the gather still waits for train 2, so evaluate stays blocked.
    assert any(n.name == "evaluate" for n, _ in graph.blocked_frontier)
```
