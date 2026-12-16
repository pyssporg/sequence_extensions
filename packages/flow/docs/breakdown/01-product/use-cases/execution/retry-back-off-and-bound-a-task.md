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

A simulator that flakes once per case is retried instead of crashing the run, while a hung
simulator is cut off by a wall budget and a retrying step waits between attempts as part of its
policy. The request is to retry the flaky simulator and bound the hung one with a pause between
attempts; the goal keeps one flaky case and one hang from stopping the run, with the pause
declared in policy.

1. Two failures then success return the third attempt's result; when every attempt fails, the
   last error is raised and the run's verdict names the failure.
2. A 2 s sleeper under a 0.1 s budget fails within 0.5 s; the budget bounds each attempt
   separately so a later attempt gets a fresh one.
3. Work that outlives its budget is abandoned with its late result never appearing in the record;
   the pause between attempts is declared in policy, and zero delay is the default.

**Evidence.** `packages/flow/tests/test_node.py:102` covers retry counts, backoff wall time,
timeout promptness, per-attempt budget, and wrapping; `packages/flow/tests/test_run.py:342`
covers a step timeout as an error in the run's verdict.

What each attempt writes to the record is (Audit a run) `CP-020`. A task that outlives its budget
is abandoned; its late work is not awaited and its late result is never adopted.
