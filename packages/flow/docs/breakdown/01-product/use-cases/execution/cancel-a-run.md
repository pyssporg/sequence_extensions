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

The operator stopping a long or misconfigured campaign uses this capability to
end one run without killing the host; without it, only a timeout or process kill
stops further work.

---

A long or misconfigured campaign can be stopped while it runs. The run stops
starting new work, and the operator keeps a complete account of where it ended.

**The request** is "stop this one run without killing the host process."

**The goal** is to stop new work, skip what has not started, and leave a
complete record of the cancellation.

**The observable outcome** is that the run ends as cancelled after the operator
asks it to stop. No new task starts, no failed task is retried, work that has
not started is recorded as skipped, late results do not enter the record, and a
task already running is allowed to finish.

1. The operator can cancel one run without cancelling another run in the same
   process.
2. The run record is complete when the run returns and names cancellation as
   the verdict.
3. A requested cancellation is a normal outcome, not an error.
4. Work already running is not interrupted; a hung task still needs its timeout
   (`CP-019`).
5. A hard stop remains outside the engine.

**The evidence** is that the public cancellation path is not yet built;
`packages/flow/tests/test_cancellation.py` covers abandoned work and timeouts, not an
operator stop.

**Where it fits.** The record the cancellation closes is (Audit a run) `CP-020`;
keeping other runs alive is (Run flows concurrently in one process) `CP-023`; the
shell entry point is (Start runs from a shell or pipeline) `CP-028`.

**Where it strains.** A running task cannot be interrupted, so cancellation
takes effect at the next safe point; already-started work still finishes.
