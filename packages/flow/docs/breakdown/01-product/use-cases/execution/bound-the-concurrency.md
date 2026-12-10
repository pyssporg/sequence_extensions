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

The engineer whose licence allows only eight simulators uses this capability to
cap concurrent work and to share one budget across runs; without it, the run
exceeds the licence and a caller-owned budget is left unusable.

---

Concurrent steps never exceed a limit the caller chooses, and a caller may
instead bring one shared budget that serves several runs and stays usable after
each.

**The request** is "do not exceed the eight simulators the licence allows."

**The goal** is to cap concurrent steps at a caller-chosen limit and to keep a
caller-supplied shared budget usable across runs.

**The observable outcome** is that a limit of one serializes two 0.1 s steps to
at least 0.2 s; two runs in sequence share one caller-supplied budget that stays
usable after each; and a shared-budget value the run cannot use is rejected
before the run starts.

1. A limit of one serializes two 0.1 s steps to at least 0.2 s.
2. A higher limit lets that many ready steps run at once and never more.
3. Two runs in sequence share one caller-supplied budget, which neither run
   shuts down.
4. A budget value the run cannot use is rejected before any step runs.
5. A failed run still leaves the shared budget usable; sharing it means runs
   contend for the same limit.

**The evidence** is three cases in `packages/flow/tests/test_run.py`:
`test_max_workers_bounds_concurrency`;
`test_caller_owned_pool_is_reused_and_not_settled`;
`test_caller_owned_pool_is_drained_not_settled_on_error`; and
`packages/flow/tests/test_options.py::test_run_options_validate_explicit_values` for the
rejection before a run.

**Where it fits.** Independent tasks running at the same time is
(Run independent tasks concurrently) `CP-017`.

**Where it strains.** A hard limit chosen too low serializes work, and runs that
share one budget compete for it.
