---
id: CP-087
type: capability
title: Cancel a running job
summary: Hard-stop one running job without promising a complete run record; keep reported attempts, finished-job outcomes, the server, and other jobs
date: 2026-12-14
status: current
---

# Cancel a running job

## Purpose

The operator watching a run that is wrong or stuck uses this capability to hard-stop its worker process group and keep attempts already reported; without it, only a timeout or shutting down the server stops the worker.

---

The operator watching a run that is wrong or stuck needs to hard-stop its worker process group without killing the GUI or disturbing other runs. Stopping ends further work in that process group and keeps the attempts already shown; detached descendants and external work can continue.

**The request** is "stop this job without killing the GUI."

**The goal** is to hard-stop one running job's worker process group, leave the server and other jobs alone, and keep the record of what was already reported. This is not cooperative library cancellation and does not promise a finalized run record.

**The observable outcome** is that the job ends as cancelled, the browser shows that outcome, asking to stop again is harmless, an already-finished job keeps its final outcome, attempts already shown stay visible, and other jobs and the web server keep running.

1. Stopping an active job ends it as cancelled.
2. Stopping again is harmless, and stopping an already-finished job leaves its final outcome unchanged.
3. The attempts already shown remain visible; completed work is not erased.
4. Other jobs and the web server keep running.
5. The browser shows the stopped outcome.

**Where it fits.** It sits during (Start a run and read its verdict) `CP-085` and after attempts have appeared under (Watch a run while it runs) `CP-062`; preparing the plan whose run it stops is (Prepare a run in the browser) `CP-038`.

**Where it strains.** Stopping is a hard stop, not a checkpoint the run can observe and not the library's cooperative cancellation with its complete-record promise. A stopped job ends with no result, so the verdict can show only cancellation and the attempts already reported. A step that was running when it stopped leaves no completed record, and the GUI cannot show what that step had done internally. Work outside the worker process group remains caller-owned.
