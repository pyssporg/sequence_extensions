---
id: CP-075
type: capability
title: Rely on one shared dependency
summary: A dependency consumed by several dependents is evaluated once, and a returned pending result is forwarded as the step's result rather than awaited again
date: 2026-12-14
status: current
---

# Rely on one shared dependency

## Purpose

The engineer wiring two steps to the same predecessor uses this capability to get one evaluation and one settled value at each dependent; without it, the shared step is re-run or its pending result is awaited twice.

---

A graph often has one step whose result several later steps need. The caller builds one future, passes it to each dependent, and expects the work to happen once: the function is called a single time, every dependent receives that value, and rebinding the same graph does not enqueue the step again. The same expectation applies when a step finishes by returning another pending result: that result is forwarded as the step's own instead of being awaited a second time by a worker.

**The request** is "let several steps share one result without running it twice or waiting twice."

**The goal** is one evaluation per shared dependency, the same settled value at each dependent, and a returned pending result forwarded as the step's result rather than awaited again.

**The observable outcome** is that a shared step's function runs exactly once for two dependents, both dependents receive its value, rebinding or re-wiring neither adds a node nor re-runs a settled step, a step that returns another graph node yields the inner value as its own, and a returned plain future is joined without a worker blocking on it.

1. A dependency consumed by two dependents executes its function exactly once.
2. Each dependent receives the shared value.
3. Rebinding the same graph keeps the node set stable and does not run a settled step again.
4. A step that returns another graph node yields the inner value through the outer result.
5. A step that returns a plain future yields that value too, with no worker waiting on the handoff.

**The evidence** for one evaluation is
`packages/futures/tests/test_graph_future.py:140`
(`test_diamond_graph_shared_dependency`), which asserts one call to the shared
function at `:163`; `:303` (`test_bind_is_idempotent`) and `:436`
(`test_double_wire_double_submit_idempotent`) cover rebinding and re-wiring,
and `:424` (`test_bind_graph_dedup`) covers a stable node set. Forwarding a
returned graph node is `:80` (`test_nested_future_multinested`) and `:89`
(`test_nested_future_multinested_2`). The mechanism is
`packages/futures/src/sequence_extensions/futures/_node.py:182` (one
callback per pending dependency), `_node.py:215` (`queued` guards a second submit),
`_pool.py:219` (node ids deduplicated per pool), and `_node.py:240`..`:248` (a returned
`GraphFuture` or plain `Future` is chained; no worker waits). The plain-`Future`
return path at `_node.py:245` has no dedicated test; the only tested plain future is an
input, at `packages/futures/tests/test_contracts.py:157`
(`test_is_dependency_predicate`) and
`packages/futures/examples/graph_futures.py:51`, run by
`packages/futures/tests/test_examples.py:15`.

**Where it fits.** Building the graph that holds the shared step is (Evaluate a
dependency graph) `CP-066`; a step that hands back another pending result is
(Chain a returned future) `CP-067`; reading the shared value is (Bound and
inspect a result) `CP-068`; keeping evaluations separate is (Keep pools
isolated and graphs acyclic) `CP-069`; what happens when the shared step fails
is (Decide what a failure does) `CP-076`.

**Where it strains.** "Once" is once per pool: a node bound to one pool is
rejected by another (`packages/futures/tests/test_contracts.py:196`,
`test_cross_pool_bind_is_rejected`), and a node no pool ever binds never runs.
Forwarding carries only the value; the returned work's policy and record stay
with its owner. The plain-`Future` return path is implemented but untested on
its own.
