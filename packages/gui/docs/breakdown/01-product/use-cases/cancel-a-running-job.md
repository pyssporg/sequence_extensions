---
id: CP-087
type: capability
title: Cancel a running job
summary: Stop a running job and keep the attempts already shown
date: 2026-12-14
status: current
---

# Cancel a running job

## Purpose

The operator watching a run that is wrong or stuck uses this capability to stop it and keep the attempts already reported, so no more work is spent; without it, only a process kill or timeout ends the job.

---

While a job is running, the operator presses Cancel. The server stops that job's process group, the stream ends as cancelled, and the attempts already shown stay in the log; the other jobs and the web server keep running.

**The request** is "stop this job without killing the GUI."

**The goal** is to stop further work for one job, leave the server and other jobs alone, and keep the record of what was already reported.

**The observable outcome** is that the job ends as cancelled, the page shows that state, cancel can be pressed again without harm, an already-finished job keeps its final state, and attempts that had already arrived remain visible.

1. Cancel is available while a job is active and sends a cancel request for that job.
2. The job ends as cancelled and the stream closes with a done event.
3. Cancelling twice is harmless, and cancelling a finished job leaves its final state.
4. The attempts already appended remain visible; completed work is not erased.
5. Other jobs and the web server keep running.

**The evidence** is `packages/gui/tests/test_jobs.py:100-119`, which proves cancel kills a running job and is idempotent; `:139-148`, which proves cancelling a finished job leaves it succeeded; and `packages/gui/tests/test_api.py:228-248`, which proves the cancel route returns `cancelled` and 404 for an unknown id. The cancel request path is checked only as a string in the source (`test_static.py:123-129`); the control and its handler have no test (`app.js:1490-1517`). No test runs two jobs at once, so other jobs continuing is source-only (`jobs.py:185-195`). The stream drains the log before it emits `done` (`jobs.py:235-246`), but no test proves that records already shown survive a cancel in the browser, and no test asserts what the run log holds at the moment of the kill.

**Where it fits.** It sits during (Start a run and read its verdict) `CP-085` and after attempts have appeared under (Watch a run while it runs) `CP-062`; the plan whose run it stops is (See the plan as a simple graph) `CP-038`. Choosing and preparing that run is (Pick a flow to run) `CP-083` and (Set a run's inputs in the browser) `CP-084`, and per-node policy is (Tune per-node policy for one run) `CP-086`.

**Where it strains.** Cancellation is a hard stop of the job's process group (`jobs.py:365-379`), not a checkpoint the run can observe. A cancelled job returns before reading a result (`jobs.py:339-341`), so the verdict strip can name only `cancelled` and whatever records had already been flushed. A step that was running at the kill leaves no completed record, and the GUI cannot show what that step had done internally.
