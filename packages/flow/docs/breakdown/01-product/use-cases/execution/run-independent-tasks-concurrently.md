---
id: CP-017
type: capability
title: Run independent tasks concurrently
summary: Independent steps inside one run execute at the same time; the run returns only once every step has finished
date: 2026-10-14
status: current
---

# Run independent tasks concurrently

## Purpose

The engineer running a campaign of independent simulations uses this capability to execute them
at once; without it, the simulations run in series and the run can return while work is still
running.

---

Six simulations, each a fraction of a second of work, run at once instead of in series, and the
run does not return while any of its work is still running. The request is to run six independent
simulations at once, not in series; the goal keeps each simulation independent and lets the run
return only when all its work has finished.

1. Six parallel 0.15 s steps finish under 0.6 s while the same work in series needs at least
   0.9 s; each attempt's record names where it ran.
2. The run returns only after every step it launched has finished; more ready work than can run
   at once waits, and the run still returns only after all of it finishes.

**Evidence.** `packages/flow/tests/test_run.py:180` has
`test_max_workers_bounds_concurrency`; `packages/flow/tests/test_run.py:90` has
`test_run_drains_pending_fire_and_forget_children`; `packages/flow/tests/test_settle.py:36` has
`test_fast_slow_and_fire_and_forget_nodes_are_all_drained`; and
`packages/flow/tests/test_acceptance.py:125` asserts campaign parallelism.

The limit on concurrent work is (Bound the concurrency) `CP-021`; dependency ordering is (Order
dependent tasks — general DAG) `CP-018`. Concurrency is bounded by the caller's limit and one
machine; work beyond the limit waits in the same run.
