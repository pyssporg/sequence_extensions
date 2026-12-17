---
id: IMP-050
type: imp
title: Planning and plan-edit coverage example
summary: Worked example for exporting a value-bearing plan and overriding an expand parameter
date: 2026-12-15
status: implemented
---

# Planning and plan-edit coverage example

## Purpose

The maintainer verifying planning coverage uses this item to see the value-bearing plan export and override example; without it, that path has no worked acceptance example.

---

Planning and plan edit: the value-bearing export is the plan, listing every settable input and feeding the override and `plan.json`; plan comparison is external. The example constructs the shared `campaign` from (Shared flow campaign graph definitions) `IMP-045` at limit 2, exports the plan before the edit with `values=True`, overrides `expand` to set `limit` to 3, and exports the plan after the edit. Before and after are plain plan documents compared with external tools.

```python
with FlowExecutor() as flow:
    graph = flow.construct(campaign, 2)
    before = flow.export_plan(graph, values=True)
    flow.override(graph, graph.find("expand"), params={"limit": 3})
    after = flow.export_plan(
        graph, values=True
    )  # before and after are plain plan documents; compare them with external tools.
```
