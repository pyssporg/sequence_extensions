---
id: CP-019
type: capability
title: Retry, back off, and bound a task
summary: A flaky step is tried again after a pause; a hanging step is cut off by a per-attempt wall-clock budget
date: 2026-10-14
status: current
---

# Retry, back off, and bound a task

## Purpose

The engineer running a flaky simulator uses this capability to retry it after a pause and to
bound each attempt with a wall-clock budget; without it, one flaky case crashes the run and one
hung simulator hangs it.

---

A simulator that flakes once per case is retried instead of crashing the run, while a hung simulator is cut off by a time limit and a retrying step waits between attempts as part of its policy.

**The request** is "retry the flaky simulator and bound the hung one with a pause between attempts."

**The goal** is that one flaky case and one hang do not stop the run, with retries, pause, and time limit declared in policy.

**The observable outcome** is that a step that fails transiently succeeds on a later attempt, a step that hangs is cut off at its time limit, and a failure that exhausts its attempts is reported as the run's failure. Each attempt is bounded separately, so a later attempt gets a fresh limit, and the pause between attempts is declared in policy and may be none. An attempt that outlives its limit is abandoned and its late result never enters the record. Policy on a nested or composite sub-workflow bounds only that sub-workflow's own attempt; inner steps and returned work need their own policy to be bounded.

1. A step that fails once or twice succeeds on a later attempt and returns that attempt's result.
2. When every attempt fails, the last error is reported and the run's verdict names the failure.
3. A hanging step is cut off at its time limit rather than waiting for it to finish, and each retry gets a fresh limit.
4. Attempts are recorded in order, including each failed and each successful attempt; the pause between attempts is declared in policy and may be none.
5. An attempt that outlives its time limit is abandoned and its late result never enters the record; policy on a nested or composite sub-workflow bounds only its own attempt, while inner steps and returned work need their own policy.

**Where it fits.** What each attempt writes to the record is (Audit a run) `CP-020`; composition as a reusable sub-workflow is (Reuse a sub-workflow as one step) `CP-030`. Retry count, pause, and time limit are declared with the step, so the same code and inputs run under the same policy.

**Where it strains.** A step that outlives its limit is abandoned; its late work is not awaited and its late result is never adopted. Policy on a nested or composite sub-workflow bounds only that sub-workflow's own attempt, so a composite time limit does not bound its inner steps or returned work; each step that may hang needs its own timeout.
