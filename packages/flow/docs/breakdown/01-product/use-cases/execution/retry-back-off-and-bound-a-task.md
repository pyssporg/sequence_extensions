---
id: CP-019
type: capability
title: Retry, back off, and bound a task
summary: Declared retry, pause, and per-attempt time limits reach the run's verdict and ordered attempt record, with nested policy bounded to its own attempt
date: 2026-10-14
status: current
---

# Retry, back off, and bound a task

## Purpose

The engineer running a flaky simulator uses this capability to carry declared retry, pause, and
time-limit policy into one audited run's verdict and record; without it, one flaky case crashes the
run and one hung simulator hangs it.

---

A flaky simulator and a hung simulator are handled under declared policy, and the run reports the outcome: a transient failure succeeds on a later attempt, an exhausted failure appears as the run's failure, and every attempt is recorded in order. A per-attempt limit and pause are declared where the step is built, so the same code and inputs give the same verdict, and a late result past the limit never enters the record.

**The request** is "run the flaky simulator under a retry policy and the hung one under a time limit, with both reflected in the run's verdict and record."

**The goal** is that one flaky case and one hang do not stop the run, with retries, pause, and time limit declared in policy and reflected in the run's verdict and attempt record.

**The observable outcome** is that a step that fails transiently succeeds on a later attempt, a step that hangs is cut off at its time limit, and a failure that exhausts its attempts is reported as the run's failure. Each retry is recorded as its own attempt under a fresh limit, and the pause between attempts is declared in policy and may be none. An attempt that outlives its limit leaves its late result out of the record. Policy on a nested or composite sub-workflow bounds only that sub-workflow's own attempt; inner steps and returned work need their own policy to be bounded.

1. A step that fails once or twice succeeds on a later attempt and returns that attempt's result.
2. When every attempt fails, the last error is reported and the run's verdict names the failure.
3. A hanging step does not hold the run past its time limit, and each retry is recorded as its own attempt with a fresh limit.
4. Attempts are recorded in order, including each failed and each successful attempt; the pause between attempts is declared in policy and may be none.
5. A late result from an attempt that outlives its time limit never enters the record; policy on a nested or composite sub-workflow bounds only its own attempt, while inner steps and returned work need their own policy.

**Where it fits.** What each attempt writes to the record is (Audit a run) `CP-020`; composition as a reusable sub-workflow is (Reuse a sub-workflow as one step) `CP-030`; retry, pause, and per-attempt time-limit mechanics are the futures package's (Set retry and time limits on a step) capability, while the run owns the policy scope, ordered attempt record, and verdict. Retry count, pause, and time limit are declared with the step, so the same code and inputs run under the same policy.

**Where it strains.** A step that outlives its limit leaves late work unawaited and its late result out of the record. Policy on a nested or composite sub-workflow bounds only that sub-workflow's own attempt, so a composite time limit does not bound its inner steps or returned work; each step that may hang needs its own timeout.
