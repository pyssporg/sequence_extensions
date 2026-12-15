---
id: CP-023
type: capability
title: Run flows concurrently in one process
summary: Several campaigns run at the same time in one process without interfering with each other
date: 2026-10-14
status: current
---

# Run flows concurrently in one process

## Purpose

The program running several campaigns at once uses this capability to keep them
side by side in one process without interference; without it, one campaign's
work can stop another's and a shared context is corrupted.

---

Several campaigns run at the same time in one process, for example a server
handling two requests, each managing its own work by default while a caller may
deliberately share one concurrency budget.

**The request** is "run two campaigns at the same time without one interfering
with the other."

**The goal** is to let each campaign manage its own work by default, or share
one concurrency budget when the caller chooses, and to keep stopping one
campaign from stopping the other.

**The observable outcome** is that both campaigns complete and each leaves a
complete record of its run, and stopping one campaign's work does not stop the
other's, whose spared work still completes.

1. Two campaigns submitted at the same time both complete, and each leaves a
   complete record of its own run.
2. Stopping one campaign's work does not stop the other's, whose spared work
   still completes.
3. Each campaign manages its own work by default; a caller may deliberately
   share one concurrency budget.
4. A campaign that runs work on another core, and then stops, does not cancel
   another campaign's queued work.
5. Campaigns share one process and one machine; isolation across hosts is out of
   scope.

**The evidence** is
`packages/flow/tests/test_run.py::test_caller_owned_pool_is_reused_not_closed`
(a shared budget serves runs in sequence);
`packages/flow/tests/test_cancellation.py::test_cancel_affects_only_that_run`
(stopping one run leaves another `ok`); and
`packages/futures/tests/test_graph_future.py::test_pool_exit_spares_other_pools_nodes`
(one pool's exit does not cancel another pool's nodes).

**Where it fits.** Concurrency limits and shared-budget ownership are
(Bound the concurrency) `CP-021`.

**Where it strains.** Campaigns share one process and one machine; isolation
across hosts is out of scope.
