---
id: CP-066
type: capability
title: Evaluate a dependency graph
summary: Run a requested dependency graph in dependency order, overlap independent branches, evaluate shared steps once per evaluation, and fail a cycle visibly
date: 2026-12-17
status: current
---

# Evaluate a dependency graph

## Purpose

The engineer running a multi-step calculation uses this capability to evaluate steps whose inputs are other steps' results; without it, ordering, shared work, and waiting must be hand-coded.

---

A calculation splits into steps, and some steps need the results of others before they start. The caller asks for one final result and expects the evaluation to follow the declared dependencies, overlap independent branches, run only the steps that result needs, and run a shared step once per evaluation. Re-requesting an unchanged evaluation does not run a settled step again; changing an input is a new evaluation path, described in (Change one input and re-run only affected steps) `CP-091`.

**The request** is "run these steps in dependency order and give me the final result."

**The goal** is an evaluation in which every requested step runs once, each step receives its dependencies' results, independent branches overlap within the caller's concurrency bound, and a cycle fails instead of hanging.

**The observable outcome** is that the final step returns the expected value, a step with several dependencies receives all their values, independent branches can overlap, steps outside the requested graph never run, a shared step runs once per evaluation, a cycle reports an error, and an unchanged re-request runs nothing again.

1. A graph with several dependency layers returns the final computed value, and a step with more than one dependency receives every resolved value.
2. Independent branches can overlap, and the number of steps running at once never exceeds the declared concurrency bound.
3. Requesting one result evaluates only the steps reachable from it; steps no request reaches never run.
4. A step consumed by several dependents runs once for that evaluation, and each dependent receives the same value.
5. A cycle fails visibly instead of hanging, and re-requesting the same unchanged evaluation runs no settled step again.

**The evidence** for ordering, shared work, multi-input steps, and reachability is `packages/futures/tests/test_graph_future.py:111` (`test_nested_future_split`), `:140` (`test_diamond_graph_shared_dependency`, one call asserted at `:163`), `:558` (`test_multi_dependency_node`), and `:178` (`test_unbound_node_fn_never_called`). The unchanged re-request is `:303` (`test_bind_is_idempotent`), `:433` (`test_bind_graph_dedup`), and `:445` (`test_double_wire_double_submit_idempotent`). Overlap and the concurrency bound are `packages/futures/tests/test_contracts.py:61` (`test_diamond_branches_overlap_within_the_bound`), `:97` (`test_independent_roots_overlap_when_bound_before_read`), and `:120` (`test_concurrency_never_exceeds_max_workers`). A visible cycle is `packages/futures/tests/test_graph_future.py:422` (`test_pool_cycle_detection_public_path`); the diamond example runs in `packages/futures/tests/test_examples.py:16` (`test_graph_futures_diamond`), over `packages/futures/examples/graph_futures.py:28` (`diamond_graph`).

**Where it fits.** A step may hand back another pending result (Chain a returned future) `CP-067`; waiting or inspecting a value is (Bound and inspect a result) `CP-068`; side-by-side evaluations are (Isolate independent evaluations) `CP-069`; changing an input after a run is (Change one input and re-run only affected steps) `CP-091`; bounding one step's attempts is (Declare a step's attempt bound) `CP-090`.

**Where it strains.** Parallelism stays inside one running program and is bounded, not distributed. Independent roots overlap only when they are all in flight before the first result is read; reading one root at a time runs them one at a time. "Runs once" and "reruns nothing" hold for an unchanged evaluation; a changed input invalidates affected work as (Change one input and re-run only affected steps) `CP-091` describes. The library keeps no run record.
