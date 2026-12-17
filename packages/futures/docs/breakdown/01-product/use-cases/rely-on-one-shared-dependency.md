---
id: CP-075
type: capability
title: Rely on one shared dependency
summary: A dependency consumed by several dependents is evaluated once and each dependent receives the same settled value; re-requesting the same evaluation adds no node and re-runs no settled step
date: 2026-12-17
status: current
---

# Rely on one shared dependency

## Purpose

The engineer wiring two steps to the same predecessor uses this capability to get one evaluation and one settled value at each dependent; without it, the shared step is re-run for each dependent.

---

A graph often has one step whose result several later steps need. The caller builds one future, passes it to each dependent, and expects the work to happen once: the function is called a single time, every dependent receives that value, and asking again for the same evaluation does not do the work again.

**The request** is "let several steps share one result without running it twice."

**The goal** is one evaluation per shared dependency and the same settled value at each dependent.

**The observable outcome** is that a shared step's function runs exactly once for several dependents, every dependent receives its value, and re-requesting the same evaluation neither adds a node nor re-runs a settled step.

1. A dependency consumed by several dependents executes its function exactly once.
2. Each dependent receives the shared value.
3. Re-requesting the same evaluation keeps the node set stable and does not run a settled step again.

**The evidence** for one evaluation is `packages/futures/tests/test_graph_future.py:140` (`test_diamond_graph_shared_dependency`), which asserts one call to the shared function at `:163`; `:303` (`test_bind_is_idempotent`) and `:436` (`test_double_wire_double_submit_idempotent`) cover repeated requests, and `:424` (`test_bind_graph_dedup`) covers a stable node set.

**Where it fits.** Building the graph that holds the shared step is (Evaluate a dependency graph) `CP-066`; forwarding a returned pending result is (Chain a returned future) `CP-067`; reading the shared value is (Bound and inspect a result) `CP-068`; keeping evaluations separate is (Keep pools isolated and graphs acyclic) `CP-069`; what happens when the shared step fails is (Decide what a failure does) `CP-076`.

**Where it strains.** "Once" is once per evaluation: a node already bound to one evaluation is rejected by another (it must be claimed by exactly one), and a node no evaluation ever binds never runs.
