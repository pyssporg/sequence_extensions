---
id: CP-069
type: capability
title: Keep pools isolated and graphs acyclic
summary: Independent evaluations in one process cancel only their own work, a cycle fails instead of hanging, and steps never run without a request
date: 2026-12-10
status: current
---

# Keep pools isolated and graphs acyclic

## Purpose

The host running several graph evaluations in one process uses this capability to keep their lifetimes separate and reject a cycle before it hangs; without it, one cleanup cancels another's work or a cycle deadlocks the host.

---

Several independent evaluations may share one process, for example two campaigns or a campaign beside an embedding tool. Each must clean up its own work without touching the other, and a graph that loops back on itself must fail visibly instead of waiting forever.

**The request** is "let independent evaluations share a process without cancelling each other, and fail a cycle instead of hanging."

**The goal** is separate lifetimes, a reported cycle, no work without a request, and safe concurrent requests.

**The observable outcome** is that cleanup in one evaluation leaves another's pending work untouched, a step never requested by any evaluation never runs, a cyclic graph reports an error while the host stays usable, and an invalid concurrency bound is rejected before work starts.

1. Ending one evaluation cancels only its own pending work; work in another evaluation still completes.
2. A step that no evaluation requested never runs.
3. A cyclic graph reports an error instead of hanging, and a later graph still runs.
4. Concurrent requests on one evaluation do not corrupt each other's results.
5. An invalid concurrency bound is rejected before any work starts, and queued work cancelled by its own evaluation does not run.

**The evidence** is `packages/futures/tests/test_graph_future.py:280` (`test_pool_exit_spares_other_pools_nodes`), `:267` (`test_unbound_node_survives_unrelated_pool_exit`), `:413` (`test_pool_cycle_detection_public_path`), `:396` (`test_pool_cycle_detection_whitebox`), `:220` (`test_concurrent_binds_on_one_pool_are_safe`), `:250` (`test_pool_rejects_invalid_max_workers`), and `:229` (`test_cancelled_queued_node_does_not_run_its_body`).

**Where it fits.** The work being isolated is (Evaluate a dependency graph) `CP-066`; chained work is (Chain a returned future) `CP-067`; reading a cancelled or failed result is (Bound and inspect a result) `CP-068`.

**Where it strains.** Isolation is per evaluation inside one process, not a sandbox or a distributed scheduler. Cleanup stops queued work; it does not promise to interrupt a step already running. Cycle detection happens when an evaluation starts, not when a step is constructed.
