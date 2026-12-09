---
id: CP-019
type: capability
title: Retry, back off, and bound a task
summary: A flaky node is tried again after a pause; a hanging node is cut off by a per-attempt wall-clock budget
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
while a hung simulator is cut off by a wall budget and a retrying node waits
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

**The evidence** is `tests/flow/test_node.py` — retry counts, backoff wall
time, timeout promptness, per-attempt budget, wrapping.

**Where it fits.** What each attempt writes to the record is
(Audit a run) `CP-020`.

**Where it strains.** How the need is met belongs to
(Shipped surface) `INFO-002` and (Engine design) `INFO-011`.
