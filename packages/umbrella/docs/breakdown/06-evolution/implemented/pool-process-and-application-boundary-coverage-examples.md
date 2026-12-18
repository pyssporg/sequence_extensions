---
id: IMP-049
type: imp
title: Pool, process, and application-boundary coverage examples
summary: Worked examples for shared pools, process workers, the headless run API, the runner, and the GUI
date: 2026-12-15
status: implemented
---

# Pool, process, and application-boundary coverage examples

## Purpose

The maintainer verifying pool and application-boundary coverage uses this item to see shared-pool, process-worker, headless, runner, and GUI examples; without it, those boundaries have no worked example.

---

Pools and process-backed attempts: a shared pool is a `RecursivePool` passed as `pool=`, and `max_workers` bounds the executor's default thread pool. `process_workers=N` is mutually exclusive with `pool=` and selects process-backed attempts for non-root nodes with `N` workers; the root body runs on the driver. Each node attempt runs through `RecursiveFuture(process=True, timeout=..., retries=..., retry_delay=..., on_attempt=...)`, backed by `ProcessFuture` in the `sequence_extensions.futures` library: one spawn child per attempt, with timeout, retry, and cancel/kill owned by the futures library. There is no process-dispatch pool in `flow`.

```python
with FlowExecutor(pool=shared_pool) as flow:
    run = flow.run(flow.construct(campaign, 2))

with FlowExecutor(process_workers=2) as flow:
    run = flow.run(flow.construct(campaign, 2))
```

Application boundaries: the headless run API is a public application surface, not core: `run_flow` and its helpers are the minimal one-call path for a host program to run a flow. `flow-runner` and the GUI are richer applications — selection flags, preview, plan editing, job control — so they build on the core, not on the headless unit. The GUI owns hard termination; `FlowExecutor` owns cancellation; none belongs to `FlowGraph`.

```python
headless = run_flow(project / "flows.py", flow_name="campaign", cwd=project, plan_only=True)
# GUI cancel: await jobs.cancel(job_id)
```
