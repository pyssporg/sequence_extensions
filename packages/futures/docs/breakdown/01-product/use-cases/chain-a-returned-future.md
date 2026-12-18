---
id: CP-067
type: capability
title: Forward a pending result from a step
summary: A step can hand back another pending result and the caller reads its value or failure through the outer step, whether that work belongs to the same graph or lives outside it, without tying up execution capacity
date: 2026-12-17
status: current
---

# Forward a pending result from a step

## Purpose

The engineer composing a step whose work produces another pending result uses this capability to forward that result as the step's own; without it, nested work needs a separate wait loop or blocks the step.

---

A pending result is a value or failure that arrives later. A step may hand back such a result as its own. When that work belongs to the same graph, it becomes part of the same evaluation: its own dependencies run, the outer result yields the inner value once ready, and after the handoff a later view shows the inner work and its connection alongside declared ones. Work created outside the graph is joined only for its value or failure: it never becomes a graph step or connection, and its owner stays responsible for it. Either way the caller reads the outer result without a wait loop to unwrap it, and no execution capacity waits on the handoff.

**The request** is "let this step hand back another pending result and give me that value as its result."

**The goal** is a chain in which same-graph inner work is evaluated once as part of the graph and shown as returned work in a later view, outside pending work is joined as value or failure only, a failure inside returned work surfaces on the outer step, a returned-work cycle fails instead of hanging, and no execution capacity waits on the handoff.

**The observable outcome** is that the outer result equals the inner result; same-graph inner work is part of the same evaluation and appears as a returned connection in a later view; a pending result created outside the graph is joined the same way but stays invisible as a step or connection; a failure inside the returned work surfaces on the outer step; and a returned result that forms a cycle reports an error instead of hanging.

1. A step that hands back another step in the same graph yields that inner value through the outer result, and the inner step is evaluated once as part of the same graph.
2. A step that hands back a pending result created outside the graph yields its value or failure too, and that result stays invisible as a graph step or connection.
3. A failure inside the returned work surfaces as the outer step's failure.
4. A returned result that forms a cycle fails visibly rather than hanging.
5. Forwarding holds no execution capacity while the returned work is pending, and the caller needs no separate wait loop.

**Where it fits.** Building the graph that supplies the inner result is (Evaluate a dependency graph) `CP-066`; reading the forwarded value is (Bound and inspect a result) `CP-068`; a failure's meaning is (Decide what a failure does) `CP-076`; seeing the resolved inner graph and its returned connection is (Inspect a graph's shape and connections) `CP-088`; setting time and retry limits on a step is (Set retry and time limits on a step) `CP-090`.

**Where it strains.** Forwarding does not merge attempt bounds or records from the returned work. The caller still owns what the returned work does, how long it runs, and how its failure is interpreted. A returned pending result outside the graph stays value-only and has no place in the graph's shape. A step run in a separate process cannot hand back pending work; it must return a concrete value, so the handoff is refused with an error there.
