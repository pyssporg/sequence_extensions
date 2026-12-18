---
id: CP-087
type: capability
title: Cancel a running job
summary: Stop one running job and keep the attempts already shown; the server and other jobs continue
date: 2026-12-14
status: current
---

# Cancel a running job

## Purpose

The operator watching a run that is wrong or stuck uses this capability to stop that run and keep the attempts already reported, so no more work is spent; without it, only a timeout or shutting down the server ends it.

---

The operator watching a run that is wrong or stuck needs to stop it without killing the GUI or disturbing other runs. Stopping ends further work for that run and keeps the attempts already shown, so no more work is spent and what already happened is not erased.

**The request** is "stop this job without killing the GUI."

**The goal** is to stop further work for one running job, leave the server and other jobs alone, and keep the record of what was already reported.

**The observable outcome** is that the job ends as cancelled, the browser shows that outcome, asking to stop again is harmless, an already-finished job keeps its final outcome, attempts already shown stay visible, and other jobs and the web server keep running.

1. Stopping an active job ends it as cancelled.
2. Stopping again is harmless, and stopping an already-finished job leaves its final outcome unchanged.
3. The attempts already shown remain visible; completed work is not erased.
4. Other jobs and the web server keep running.
5. The browser shows the stopped outcome.

**Where it fits.** It sits during (Start a run and read its verdict) `CP-085` and after attempts have appeared under (Watch a run while it runs) `CP-062`; the plan whose run it stops is (See the plan as a graph) `CP-038`. Choosing and preparing that run is (Pick a flow to run) `CP-083` and (Set a run's inputs in the browser) `CP-084`, and per-node policy is (Tune per-node policy for one plan occurrence) `CP-086`.

**Where it strains.** Stopping is a hard stop, not a checkpoint the run can observe. A stopped job ends with no result, so the verdict can show only cancellation and the attempts already reported. A step that was running when it stopped leaves no completed record, and the GUI cannot show what that step had done internally.
