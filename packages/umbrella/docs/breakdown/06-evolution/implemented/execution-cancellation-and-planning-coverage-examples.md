---
id: IMP-048
type: imp
title: Execution, cancellation, and planning coverage examples
summary: Worked examples for recording a run, cancelling a run, and exporting a value-bearing plan
date: 2026-12-15
status: implemented
---

# Execution, cancellation, and planning coverage examples

## Purpose

The maintainer verifying execution and planning coverage uses this item to see the run, cancellation, and plan-export examples; without it, those paths have no worked acceptance examples.

---

To execute and audit a run, use the recording executor; composites remain ordinary `@node` bodies, and the execution coverage spans authoring, concurrency, DAG ordering, retry and timeout, audit, parameters outside code, and occurrence identity.

```python
with FlowExecutor(max_workers=4, log="runs", fixed_clock=True) as flow:
    graph = flow.construct(campaign, 2)
    run = flow.run(graph)
    summary = RunLog.summarize(RunLog.records(run.log))
```

Cooperative run cancellation passes a caller-owned `threading.Event` to `run`.

```python
import threading

stop = threading.Event()
with FlowExecutor(max_workers=2) as flow:
    graph = flow.construct(campaign, 2)
    # another thread or a signal handler calls stop.set()
    run = flow.run(graph, cancel=stop)
```

Planning and plan edit: the value-bearing export is the plan, listing every settable input and feeding the override and `plan.json`; plan comparison is external.

```python
with FlowExecutor() as flow:
    graph = flow.construct(campaign, 2)
    before = flow.export(graph, values=True)
    expand = graph.find("expand")
    flow.override(graph, expand, params={"limit": 3})
    after = flow.export(graph, values=True)
    # before and after are plain plan documents; compare them with external tools.
```
