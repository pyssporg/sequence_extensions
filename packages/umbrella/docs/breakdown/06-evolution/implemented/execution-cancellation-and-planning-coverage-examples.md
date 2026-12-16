---
id: IMP-048
type: imp
title: Execution and cancellation coverage examples
summary: Worked examples for recording a run and cancelling a run
date: 2026-12-15
status: implemented
---

# Execution and cancellation coverage examples

## Purpose

The maintainer verifying execution and cancellation coverage uses this item to see the run and cancellation examples; without it, those paths have no worked acceptance examples.

---

To execute and audit a run, use the recording executor; composites remain ordinary `@node` bodies, and the execution coverage spans authoring, concurrency, DAG ordering, retry and timeout, audit, parameters outside code, and occurrence identity. The example constructs the campaign at limit 2, runs the graph, and summarizes the run log records.

```python
with FlowExecutor(max_workers=4, log="runs", fixed_clock=True) as flow:
    graph = flow.construct(campaign, 2)
    run = flow.run(graph)
    summary = RunLog.summarize(RunLog.records(run.log))
```

Cooperative run cancellation passes a caller-owned `threading.Event` to `run`; another thread or a signal handler calls `stop.set()`, and a client passes `cancel=stop`.

```python
import threading

stop = threading.Event()
with FlowExecutor(max_workers=2) as flow:
    graph = flow.construct(campaign, 2)
    run = flow.run(graph, cancel=stop)  # another thread or a signal handler calls stop.set()
```
