---
id: CP-085
type: capability
title: Start a run and read its verdict
summary: Start a prepared plan, wait for the run to finish, and read how it went, including result, duration, and run log location
date: 2026-12-14
status: current
---

# Start a run and read its verdict

## Purpose

The operator who has prepared a plan uses this capability to start the run and read its verdict, so success, failure, duration, result, and log location are known without a terminal; without it, the run is unobservable.

---

The operator with a prepared plan needs to run it and learn the outcome without a terminal session. Starting the plan begins one run; the operator waits for that run to complete and reads its verdict, including the result or error, how long it took, and where its run log is. Watching attempts while the run continues belongs to (Watch a run while it runs) `CP-062`.

**The request** is "run this plan and tell me how it went."

**The goal** is to start one run and end with a readable verdict once the run completes, rather than a terminal session.

**The observable outcome** is that a prepared plan starts one run, the operator waits for it to finish, a successful run reports its result, a failed run reports its error and the steps that failed, and both report how long the run took and where its run log is.

1. A prepared plan starts one run, and its verdict appears when the run completes.
2. A successful run reports its result, duration, and the location of its run log.
3. A failed run reports its error and the steps that failed.
4. The verdict is readable in the browser without opening a terminal or reading run files by hand.

**Where it fits.** It follows (Prepare a run in the browser) `CP-038` and executes the plan that leaf prepares. Live progress while the run continues is (Watch a run while it runs) `CP-062`, and stopping it early is (Cancel a running job) `CP-087`.

**Where it strains.** A very long result is abbreviated in the verdict, and only the run log location is shown, not the other per-run files. A run that fails before any attempt is recorded has only the top-level error to show.
