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

The engineer running a flaky simulator uses this capability to retry it after a
pause and to bound each attempt with a wall-clock budget; without it, one flaky
case crashes the run and one hung simulator hangs it.

---

A simulator that flakes once per case is retried instead of crashing the run,
while a hung simulator is cut off by a wall budget and a retrying step waits
between attempts as part of its policy.

**The request** is "retry the flaky simulator and bound the hung one, with a
pause between attempts."

**The goal** is to keep one flaky case from crashing the run and one hang from
hanging it, with the pause declared as part of the policy.

**The observable outcome** is that two failures then success return the third
attempt's result; when every attempt fails, the last error is raised; a 2 s
sleeper under a 0.1 s budget fails within 0.5 s; the budget bounds each attempt
separately so a later attempt gets a fresh one; and work that outlives its
budget is abandoned with its late result never appearing.

1. Two failures then success return the third attempt's result.
2. When every attempt fails, the last error is raised and the run's verdict
   names the failure.
3. A 2 s sleeper under a 0.1 s budget fails within 0.5 s, and the budget bounds
   each attempt separately so a later attempt gets a fresh one.
4. Work that outlives its budget is abandoned, and its late result never appears
   in the record.
5. The pause between attempts is declared in the policy; zero delay is the
   default.

**The evidence** is `packages/flow/tests/test_node.py` — retry counts, backoff wall
time, timeout promptness, per-attempt budget, wrapping; `packages/flow/tests/test_run.py`
— a step timeout is an error in the run's verdict.

**Where it fits.** What each attempt writes to the record is
(Audit a run) `CP-020`.

**Where it strains.** A task that outlives its budget is abandoned; its late
work is not awaited and its late result is never adopted.
