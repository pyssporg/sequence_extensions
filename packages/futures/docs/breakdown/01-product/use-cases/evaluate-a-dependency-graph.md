---
id: CP-066
type: capability
title: Evaluate a dependency graph
summary: Run steps in dependency order, with each shared step executed once, independent steps overlapping, and only the requested graph evaluated
date: 2026-12-10
status: current
---

# Evaluate a dependency graph

## Purpose

The engineer running a multi-step calculation uses this capability to evaluate steps whose arguments are other steps' results; without it, ordering, shared work, and waiting are hand-coded.

---

A calculation splits into steps, and some steps need the results of others before they can start. Two branches may share one input step, and independent branches should not wait for each other. The caller wants the value of one final step and does not want to manage the order by hand.

**The request** is "run these steps in dependency order and give me the final result."

**The goal** is an evaluation in which every requested step runs once, each step receives its dependencies' results, and independent steps can overlap.

**The observable outcome** is that the final step returns the expected value, a step shared by two branches runs exactly once, a step with several dependencies receives all of their values, and steps outside the requested graph never run.

1. A graph with several dependency layers returns the final computed value.
2. A dependency shared by two branches runs exactly once.
3. A step with more than one dependency receives every resolved value.
4. Independent steps can overlap, and concurrency never exceeds the configured bound.
5. Requesting one result evaluates only the steps reachable from it; unrelated steps never run.

**The evidence** for ordering, shared dependencies, multi-dependency inputs, and reachability is `packages/futures/tests/test_graph_future.py:111` (`test_nested_future_split`), `:140` (`test_diamond_graph_shared_dependency`), `:551` (`test_multi_dependency_node`), `:178` (`test_unbound_node_fn_never_called`), and `packages/futures/tests/test_examples.py:16` (`test_graph_futures_diamond`), which runs the diamond at `packages/futures/examples/graph_futures.py:28`. Overlap and the bound are measured in `packages/futures/tests/test_contracts.py:64` (`test_diamond_branches_overlap_within_the_bound`), `:100` (`test_independent_roots_overlap_when_bound_before_read`), and `:123` (`test_concurrency_never_exceeds_max_workers`), each recording the peak in-flight count against the configured bound.

**Where it fits.** A step may hand back another pending result (Chain a returned future) `CP-067`; waiting or inspecting a value is (Bound and inspect a result) `CP-068`; running evaluations side by side is (Keep pools isolated and graphs acyclic) `CP-069`.

**Where it strains.** Parallelism is in process and bounded, not distributed. Independent roots overlap only when they are all in flight before the first result is read; reading one root at a time runs them one at a time. The dependency-graph facet does not declare retry or run policy, and the library keeps no run record; `ProcessFuture` is the path when a bounded attempt in a child process is needed.
