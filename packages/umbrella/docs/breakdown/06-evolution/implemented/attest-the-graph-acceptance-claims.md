---
id: IMP-041
type: imp
title: Attest the graph acceptance claims
summary: Graph-level overlap and bound, deterministic traversal, cycle rejection, exception identity and wrapping, the dependency predicate, and busy-step ownership, each attested in the futures suite
date: 2026-12-14
status: implemented
---

# Attest the graph acceptance claims

## Purpose

The maintainer deciding whether the graph acceptance claims are attested uses this item to find the futures tests that hold the observations and the claim the later overhaul replaced; without it, regression evidence would live only in flow or in deleted modules.

---

The futures suite owns the current graph and pool acceptance observations:

- Independent steps overlap within the bound: `test_bound_concurrency` in `packages/futures/tests/test_pool.py:41`.
- A shared step appears once in deterministic post-order: `test_iterate_nodes_postorder_once_with_shared_node` in `packages/futures/tests/test_graph.py:29`; deep chains stay iterative (`test_iter_postorder_handles_deep_chain_without_recursion_error`, `:257`).
- A declared cycle is rejected: `test_validate_rejects_declared_cycle` in `packages/futures/tests/test_graph.py:57`.
- A raised exception object reaches the caller unchanged: `test_root_failure_reaches_caller_unchanged` in `packages/futures/tests/test_pool.py:127`, and `test_failure_propagates_unchanged_cancels_dependents_only` at `:94` keeps identity across cancellation.
- A `BaseException` body outcome is wrapped in `RuntimeError` naming its type: `test_base_exception_from_body_is_wrapped_in_runtime_error` in `packages/futures/tests/test_future.py`.
- The dependency predicate recognizes steps and plain futures only: `test_is_dependency_recognizes_steps_and_plain_futures` in `packages/futures/tests/test_future.py`.
- The earlier multi-pool submission claim ("pools share a graph; single-flight joins") is superseded by busy-step rejection: a second evaluation is rejected when it reaches an owned step, while a direct run stays unclaimed (`test_busy_step_rejects_second_pool_evaluation_when_reached` at `packages/futures/tests/test_pool.py:207`, `test_busy_rejection_keeps_settled_results_and_cancels_pending` at `:228`, `test_direct_run_is_not_claimed_by_pool_evaluation` at `:261`, and `test_busy_rejection_cleans_pending_keeps_settled_and_releases_claims` at `:362`).

The deleted `test_contracts.py` module and its probe-era counts no longer apply; those observations now live in `test_graph.py`, `test_pool.py`, and `test_future.py`. `pytest packages/futures/tests` passes with these tests in the default gate.
