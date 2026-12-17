---
id: CP-067
type: capability
title: Chain a returned future
summary: A step may return another pending result, and its value is forwarded as the step's value, including a pending result produced outside the graph
date: 2026-12-17
status: current
---

# Chain a returned future

## Purpose

The engineer composing a step whose work produces another pending result uses this capability to forward that result as the step's own; without it, nested work needs a separate wait loop or blocks the step.

---

A step may finish its own work by producing more work, either another step in the same graph or a pending result created outside it. The caller wants the outer step's value to be the inner value once it is ready, without writing a loop to unwrap it.

**The request** is "let this step hand back another pending result and give me that value as its result."

**The goal** is a chain in which the outer step resolves to the inner value, a failure inside the returned work surfaces on the outer step, and the caller does not manage the handoff.

**The observable outcome** is that the outer result equals the inner result, a pending result produced outside the graph is joined the same way, a failing or cyclic returned result settles as an error instead of hanging, and no worker sits blocked on the handoff.

1. A step that returns another graph result yields the inner value through the outer result.
2. A step that returns a pending result produced outside the graph yields that value too.
3. A failure inside the returned work surfaces as the outer step's failure.
4. A returned result that forms a cycle settles as an error rather than hanging.
5. The caller needs no separate wait loop to unwrap the nested work.

**The evidence** is `packages/futures/tests/test_graph_future.py:80` (`test_nested_future_multinested`), `:89` (`test_nested_future_multinested_2`), `:362` (`test_chained_inner_future_raising`), `:381` (`test_chained_inner_cycle_outer_settles`), and `packages/futures/tests/test_examples.py:20` (`test_graph_futures_chained_future`) and `:24` (`test_graph_futures_plain_future_dependency`), which run the returned-future case at `packages/futures/examples/graph_futures.py:25` and the external-future case at `packages/futures/examples/graph_futures.py:49`. The plain-`Future` return path is implemented but has no dedicated test; the only tested plain future is an input, at `packages/futures/tests/test_contracts.py` (`test_is_dependency_predicate`) and `packages/futures/examples/graph_futures.py:49`, run by `packages/futures/tests/test_examples.py:24`.

**Where it fits.** Building the graph that supplies the inner result is (Evaluate a dependency graph) `CP-066`; reading the forwarded value is (Bound and inspect a result) `CP-068`; seeing the inner graph itself is (Understand a returned future's inner graph) `CP-092`.

**Where it strains.** Forwarding does not merge policy or records from the returned work. The caller still owns what the returned work does, how long it runs, and how its failure is interpreted.
