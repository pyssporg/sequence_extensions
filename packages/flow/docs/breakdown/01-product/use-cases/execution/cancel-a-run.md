---
id: CP-056
type: capability
title: Cancel a run
summary: An operator stops one running flow; no new work starts, pending work is skipped, and the run record ends as cancelled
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

**The goal** is to stop new work, skip what has not started, and leave a complete record of the cancellation.

**The observable outcome** is that the run ends as cancelled after the operator asks it to stop. No new task starts, failed work is not retried, unstarted work is recorded as skipped, late results do not enter the record, and other runs in the same process continue. A task already running is not preempted; it finishes and its result is discarded, with its attempt recorded as cancelled. Cancellation is a normal outcome, not an error, and the record is complete when the run returns.

1. After the operator asks to stop, the run ends as cancelled; no new task starts and no failed task is retried.
2. Work that had not started is recorded as skipped, and late results do not enter the record.
3. A task already running is not preempted; its attempt is recorded as cancelled and its result is discarded.
4. Stopping one run leaves other runs in the same process unaffected, and cancellation is not reported as an error.
5. A hung task still needs its own time limit (Retry, back off, and bound a task) `CP-019`, and a hard stop remains outside the engine.

**Where it fits.** The record the cancellation closes is (Audit a run) `CP-020`; keeping other runs alive is (Run flows concurrently in one process) `CP-023`.

**Where it strains.** A running task is not preempted, so cancellation takes effect at the next safe point and its result is discarded; a hung task still needs its own time limit (Retry, back off, and bound a task) `CP-019`, and a hard stop remains outside the engine.
