---
id: CP-021
type: capability
title: Bound the concurrency
summary: Concurrent work never exceeds a limit the caller chooses; a caller may instead share one budget that serves several runs without being shut down by any one
date: 2026-10-14
status: current
---

# Bound the concurrency

## Purpose

The engineer whose licence allows only eight simulators uses this capability to cap concurrent
work and to share one budget across runs; without it, the run exceeds the licence and a
caller-owned budget is left unusable.

---

Concurrent steps never exceed a limit the caller chooses, and a caller may instead bring one
shared budget serving several runs and staying usable after each. The request is not to exceed the
eight simulators the licence allows; the goal is to cap concurrent steps at a caller-chosen limit
and keep a caller-supplied shared budget usable across runs.

1. A limit of one serializes two 0.1 s steps to at least 0.2 s; a higher limit lets that many
   ready steps run at once and never more.
2. Two runs in sequence share one caller-supplied budget, which neither run shuts down; a failed
   run still leaves it usable, and sharing means runs contend for the same limit.
3. A budget value the run cannot use is rejected before any step runs.

**Evidence.** `packages/flow/tests/test_run.py:180` has `test_max_workers_bounds_concurrency`,
`:361` has `test_caller_owned_pool_is_reused_not_closed`, and `:155` has
`test_failure_cancels_pending_nodes_on_owned_pool`; `packages/flow/tests/test_options.py:20` has
`test_executor_validation` for the rejection before a run.

Independent tasks running at the same time is (Run independent tasks concurrently) `CP-017`. A
hard limit chosen too low serializes work, and runs that share one budget compete for it.
