---
id: CP-067
type: capability
title: Chain a returned future
summary: A step may hand back another pending result inside or outside the graph, and the caller reads its value or failure through the step without tying up execution capacity
date: 2026-12-17
status: current
---

# Chain a returned future

## Purpose

The engineer composing a step whose work produces another pending result uses this capability to forward that result as the step's own; without it, nested work needs a separate wait loop or blocks the step.

---

A step may finish its own work by producing more work, either another step in the same graph or a pending result created outside it. The caller wants the outer step's value to be the inner value once it is ready, without writing a loop to unwrap it, and without tying up execution capacity while the inner work is pending.

**The request** is "let this step hand back another pending result and give me that value as its result."

**The goal** is a chain in which the outer step resolves to the inner value, a failure inside the returned work surfaces on the outer step, a returned-work cycle fails instead of hanging, and no execution capacity waits on the handoff.

**The observable outcome** is that the outer result equals the inner result, a pending result created outside the graph is joined the same way, a failure inside the returned work surfaces on the outer step, a returned result that forms a cycle reports an error instead of hanging, and the caller needs no separate wait loop.

1. A step that hands back another pending result yields the inner value through the outer result.
2. A step that hands back a pending result created outside the graph yields that value too.
3. A failure inside the returned work surfaces as the outer step's failure.
4. A returned result that forms a cycle fails visibly rather than hanging.
5. Forwarding holds no execution capacity while the returned work is pending, and the caller needs no separate wait loop.

**The evidence** is `packages/futures/tests/test_graph_future.py:80` (`test_nested_future_multinested`), `:89` (`test_nested_future_multinested_2`), `:362` (`test_chained_inner_future_raising`), `:381` (`test_body_may_return_a_plain_future`, the returned pending result created outside the graph), and `:390` (`test_chained_inner_cycle_outer_settles`). The examples are run by `packages/futures/tests/test_examples.py:20` (`test_graph_futures_chained_future`) and `:24` (`test_graph_futures_plain_future_dependency`), over `packages/futures/examples/graph_futures.py:38` (`chained_future`) and `:44` (`plain_future_dependency`).

**Where it fits.** Building the graph that supplies the inner result is (Evaluate a dependency graph) `CP-066`; reading the forwarded value is (Bound and inspect a result) `CP-068`; a failure's meaning is (Decide what a failure does) `CP-076`; seeing the resolved inner graph and its returned edge is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Forwarding does not merge attempt bounds or records from the returned work. The caller still owns what the returned work does, how long it runs, and how its failure is interpreted. A returned pending result created outside the graph is joined as a value but does not appear as a step in the graph's shape.
