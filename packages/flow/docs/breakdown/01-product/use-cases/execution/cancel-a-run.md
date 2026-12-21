---
id: CP-056
type: capability
title: Cancel a run
summary: An operator stops one running flow; process-backed running work may be stopped, in-process running work is not waited on, no new work starts, pending work is skipped, and the run record ends as cancelled
date: 2026-12-10
status: current
---

# Cancel a run

## Purpose

The operator stopping a long or misconfigured campaign uses this capability to end one run without
killing the host; without it, only a timeout or killing the host stops further work.

---

A long or misconfigured campaign can be stopped while it runs, leaving a complete account of where it ended. The operator asks to stop one run while the host keeps running.

**The request** is "stop this one run without killing the host process."

**The goal** is to stop new work, record what has not started as skipped, stop process-backed running work, discard late in-process results, and leave a complete record of the cancellation.

**The observable outcome** is that the run ends as cancelled after the operator asks it to stop. No new task starts, failed work is not retried, and work that had not started is recorded as skipped. Running process-backed work may be stopped, while an in-process task already running is not waited on and its late result is discarded and never enters the record. Other runs in the same process and the host continue. Cancellation is a normal outcome, not an error, and the record is complete when the run returns.

1. After the operator asks to stop, the run ends as cancelled; no new task starts and no failed task is retried.
2. Work that had not started is recorded as skipped, and late results never enter the record.
3. Stopping process-backed running work is allowed; an in-process running task is not waited on, and its late result is discarded.
4. Stopping one run leaves other runs in the same process and the host unaffected, and cancellation is not reported as an error.
5. The record is complete when the run returns; a hard stop remains outside the engine, and a hung in-process task still needs its own time limit (Retry, back off, and bound a task) `CP-019`.

**Where it fits.** Stopping pending evaluation work without preempting running work is the futures package's (Cancel an evaluation and its pending work) capability; the record the cancellation closes is (Audit a run) `CP-020`; keeping other runs alive is (Run flows concurrently in one process) `CP-023`.

**Where it strains.** Cancellation does not wait for an in-process running task and discards its late result; a hung in-process task still needs its own time limit, and a hard stop remains outside the engine. Process-backed running work may be stopped, but the record is complete only when the run returns.
