---
id: IMP-046
type: imp
title: Inspect and control a flow before a run
summary: Examples that resolve a marked inspection frontier and open one chosen node
date: 2026-12-15
status: implemented
---

# Inspect and control a flow before a run

## Purpose

The user or maintainer checking pre-run inspection behavior uses this item to see how a marked frontier is resolved and how one node is opened; without it, the inspection and control examples are lost.

---

To inspect a flow before a run, construct and resolve the marked frontier; `prepare` is provisional, `train` is unexecuted, and `evaluate` waits on the gather. In both examples the graph starts from the shared campaign definitions, and the marked frontier is resolved before any run log is written.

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

To control what an inspection may execute, mark one cheap body and open one chosen node; other bodies stay unexecuted.

```python
with FlowExecutor(max_workers=1) as flow:
    graph = flow.construct(campaign, 2)
    flow.set_auto_resolve(graph, graph.find("expand"))
    flow.resolve(graph)
    flow.resolve(graph, graph.find("train", instance=1))
    # train 1 resolves; the gather still waits for train 2, so evaluate stays blocked.
    assert any(n.name == "evaluate" for n, _ in graph.blocked)
```
