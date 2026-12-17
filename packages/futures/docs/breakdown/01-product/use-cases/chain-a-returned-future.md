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

A future is a pending result whose value or failure arrives later. It fits into a graph in one of two ways. A future that is a step in the same graph becomes part of that evaluation: its own dependencies run, the outer step yields the inner value once it is ready, and after the outer step hands it back a later view shows the inner graph and its returned edge alongside declared edges. A future created outside the graph is joined only for its value or failure: it never becomes a graph step or edge, and its owner stays responsible for it. Either way the caller reads the outer result without a loop to unwrap it, and no execution capacity waits on the handoff.

**The request** is "let this step hand back another pending result and give me that value as its result."

**The goal** is a chain in which a same-graph inner step is evaluated once as part of the graph and shown as returned work in a later view, an outside pending result is joined as value or failure only, a failure inside returned work surfaces on the outer step, a returned-work cycle fails instead of hanging, and no execution capacity waits on the handoff.

**The observable outcome** is that the outer result equals the inner result; a same-graph inner step is part of the same evaluation and appears as a returned edge in a later view; a pending result created outside the graph is joined the same way but stays invisible as a step or edge; a failure inside the returned work surfaces on the outer step; and a returned result that forms a cycle reports an error instead of hanging.

1. A step that hands back another step in the same graph yields that inner value through the outer result, and the inner step is evaluated once as part of the same graph.
2. A step that hands back a pending result created outside the graph yields its value or failure too, and that result stays invisible as a graph step or edge.
3. A failure inside the returned work surfaces as the outer step's failure.
4. A returned result that forms a cycle fails visibly rather than hanging.
5. Forwarding holds no execution capacity while the returned work is pending, and the caller needs no separate wait loop.

**The evidence** is `packages/futures/tests/test_graph_future.py:80` (`test_nested_future_multinested`), `:89` (`test_nested_future_multinested_2`), `:362` (`test_chained_inner_future_raising`), `:381` (`test_body_may_return_a_plain_future`, the returned pending result created outside the graph), and `:390` (`test_chained_inner_cycle_outer_settles`). The examples are run by `packages/futures/tests/test_examples.py:20` (`test_graph_futures_chained_future`) and `:24` (`test_graph_futures_plain_future_dependency`), over `packages/futures/examples/graph_futures.py:38` (`chained_future`) and `:44` (`plain_future_dependency`); a step run in a separate process rejects a returned pending result at `packages/futures/tests/test_node_features.py:217` (`test_process_returned_future_is_a_clear_type_error`).

**Where it fits.** Building the graph that supplies the inner result is (Evaluate a dependency graph) `CP-066`; reading the forwarded value is (Bound and inspect a result) `CP-068`; a failure's meaning is (Decide what a failure does) `CP-076`; seeing the resolved inner graph and its returned edge is (Inspect a graph's shape and connections) `CP-088`; running a step in a separate process is (Declare a step's attempt bound) `CP-090`.

**Where it strains.** Forwarding does not merge attempt bounds or records from the returned work. The caller still owns what the returned work does, how long it runs, and how its failure is interpreted. A returned pending result outside the graph stays value-only and has no place in the graph's shape. A step run in a separate process cannot hand back pending work; it must return a concrete value, so the handoff is refused with an error there.
