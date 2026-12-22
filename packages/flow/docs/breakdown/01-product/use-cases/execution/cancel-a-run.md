---
id: CP-056
type: capability
title: Cancel a run
summary: An operator stops one flow run with one cancellation or completion verdict, no later task starts, reaped process attempts, abandoned Python calls, no overlapping same-graph rerun, and a complete record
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

**The goal** is to give accepted cancellation and completion one winner, skip pending work, and return a cancelled run with a complete logical record.

**The observable outcome** is that a stop request is accepted only while the run is active. Either accepted cancellation or completion determines the run's verdict, and a completed run never changes verdict when a later stop request arrives. Accepted cancellation ends the run as cancelled without raising, records pending work as skipped, and leaves a complete logical record at return. Other runs and the host continue.

1. A stop request is accepted only between run start and completion; accepted cancellation or completion alone determines the verdict, and a completed run never changes verdict after a later stop request.
2. Accepted cancellation records pending work as skipped, stops retries, and ends the run as cancelled without raising; the logical record is complete at return.
3. Active Python calls are abandoned without waiting and may cause side effects; engine-started process attempts terminate and reap before return, and late results never enter the record.
4. A cancelled run scope is terminal; a later run is fresh, and other runs and the host remain unaffected.
5. A new run on the same graph is rejected while any abandoned Python call from an earlier cancelled run still executes; it is allowed after all such calls exit.

**Where it fits.** Shared execution semantics belong to the futures package's (Cancel an evaluation) capability; the record the cancellation closes is (Audit a run) `CP-020`; keeping other runs alive is (Run flows concurrently in one process) `CP-023`.

**Where it strains.** Cancellation is not rollback and never undoes side effects. External scheduler jobs, processes or descendants spawned by user code, and OS signal translation remain host- and caller-owned. A hard stop can leave an incomplete record and is outside this promise. A hung active Python call still needs its own time limit (Retry, back off, and bound a task) `CP-019`.
