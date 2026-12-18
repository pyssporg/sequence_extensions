---
id: CP-085
type: capability
title: Start a run and read its verdict
summary: Start a prepared plan and read how it went, including result, duration, and run log location
date: 2026-12-14
status: current
---

# Start a run and read its verdict

## Purpose

The operator who has prepared a plan uses this capability to start the run and read its verdict, so success, failure, duration, result, and log location are known without a terminal; without it, the run is unobservable.

---

The operator with a prepared plan needs to run it and learn the outcome without a terminal session. Starting the plan begins one run; the operator can follow it to completion and read what happened, including the result or the error, how long it took, and where its run log is.

**The request** is "run this plan and tell me how it went."

**The goal** is to start one run and end with a readable verdict rather than a terminal session.

**The observable outcome** is that a prepared plan starts one run, the browser follows it to completion, a successful run reports its result, a failed run reports its error and the steps that failed, and both report how long the run took and where its run log is.

1. A prepared plan starts one run and the browser follows it to completion.
2. A successful run reports its result, duration, and the location of its run log.
3. A failed run reports its error and the steps that failed.
4. The verdict is readable in the browser without opening a terminal or reading run files by hand.

**Where it fits.** It follows (Set a run's inputs in the browser) `CP-084` and (Tune per-node policy for one plan occurrence) `CP-086`, and it executes the plan (See the plan as a graph) `CP-038` presents. Live progress during the run is (Watch a run while it runs) `CP-062`, and stopping it early is (Cancel a running job) `CP-087`.

**Where it strains.** The displayed result is abbreviated past 600 characters, and only the run log location is shown, not the other per-run files. A run that fails before any attempt is recorded has only the top-level error to show.
