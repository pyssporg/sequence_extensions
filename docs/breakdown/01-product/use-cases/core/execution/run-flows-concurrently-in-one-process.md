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
share one execution context.

**The request** is "run two campaigns at the same time without one interfering
with the other."

**The goal** is to let each campaign manage its own work by default, or share
one execution context when the caller chooses, and to keep stopping one campaign
from stopping the other.

**The observable outcome** is that both campaigns complete and each leaves a
complete record of its run, and stopping one campaign's work does not stop the
other's, whose spared work still completes.

**The evidence** is
`tests/flow/test_run.py::test_concurrent_runs_in_one_process`;
`tests/flow/test_process_pool.py::test_concurrent_runs_one_process_pool_per_run`
and `tests/graph/test_graph_future.py::test_pool_exit_spares_other_pools_nodes`.

**Where it fits.** Concurrency limits and shared-context ownership are
(Bound the concurrency) `CP-021`.

**Where it strains.** How the need is met belongs to
(Shipped surface) `INFO-002` and (Engine design) `INFO-011`.
