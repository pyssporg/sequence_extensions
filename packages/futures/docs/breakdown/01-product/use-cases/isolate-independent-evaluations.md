---
id: CP-069
type: capability
title: Isolate independent evaluations
summary: Independent evaluations in one running program cancel only their own work, accept concurrent requests, and reject an invalid concurrency bound
date: 2026-12-17
status: current
---

# Isolate independent evaluations

## Purpose

The host running several graph evaluations in one program uses this capability to keep their cancellations and results separate; without it, one evaluation's cleanup cancels another's work or corrupts its results.

---

Several independent evaluations may share one running program, for example two campaigns or a campaign beside an embedding tool. Each must cancel only its own work and leave the other's pending and completed work untouched. Requests for one evaluation may arrive concurrently, and an invalid concurrency bound must be refused before any work starts. A cycle and steps no evaluation requested are covered by (Evaluate a dependency graph) `CP-066`; confining a changed input to the affected steps is (Change one input and re-run only affected steps) `CP-091`.

**The request** is "let independent evaluations share one program without cancelling or corrupting each other."

**The goal** is separate lifetimes, safe concurrent requests, and rejection of an invalid concurrency bound before work starts.

**The observable outcome** is that ending or cancelling one evaluation leaves another evaluation's pending work untouched, a pending step that no evaluation requested stays pending, concurrent requests on one evaluation produce the correct results, and an invalid concurrency bound is rejected before any work starts.

1. Ending or cancelling one evaluation affects only its own pending work; work in another evaluation still completes.
2. A step that no evaluation requested is untouched when an unrelated evaluation ends.
3. Concurrent requests on one evaluation complete without corrupting each other's results.
4. Two evaluations racing for the same step settle with exactly one use winning; the other is refused.
5. An invalid concurrency bound is rejected before any work starts.

**The evidence** is `packages/futures/tests/test_graph_future.py:280` (`test_pool_exit_spares_other_pools_nodes`), `:267` (`test_unbound_node_survives_unrelated_pool_exit`), `:220` (`test_concurrent_binds_on_one_pool_are_safe`), and `:250` (`test_pool_rejects_invalid_max_workers`); ownership under a race is `packages/futures/tests/test_contracts.py:279` (`test_cross_pool_bind_is_rejected`) and `:290` (`test_concurrent_cross_pool_bind_has_exactly_one_winner`).

**Where it fits.** The work being isolated is (Evaluate a dependency graph) `CP-066`; chained work is (Chain a returned future) `CP-067`; reading a cancelled or failed result is (Bound and inspect a result) `CP-068`; confining an input change to its affected steps is (Change one input and re-run only affected steps) `CP-091`.

**Where it strains.** Isolation is within one running program, not a sandbox or a distributed scheduler. Ending an evaluation stops unstarted work; it does not promise to interrupt a step already running. A step already used by one evaluation cannot be taken over by another.
