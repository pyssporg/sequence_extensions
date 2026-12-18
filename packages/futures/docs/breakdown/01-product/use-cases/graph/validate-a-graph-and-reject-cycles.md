---
id: CP-098
type: capability
title: Validate a graph and reject cycles
summary: Check a graph for cycles without executing or mutating anything, walking declared dependencies or a caller-supplied relationship view and failing visibly on a cycle.
date: 2026-12-18
status: current
---

# Validate a graph and reject cycles

## Purpose

The engineer checking a graph before evaluation uses this capability to prove it has no cycle without running it; without it, a cycle surfaces only during execution or by hand-tracing connections.

---

A caller may need to know whether a graph is acyclic before evaluating it, or may hold arbitrary steps and want the same check over relationships it supplies. Validation walks reachable steps and their relationships without executing, scheduling, or changing any step. By default it follows declared dependencies and treats pending results created outside the graph as leaves; a caller may instead supply its own relationship walk over arbitrary steps. Reaching a step again while it is still being explored means a cycle, and validation fails visibly instead of hanging. Returned work is not a declared relationship; a returned-work cycle belongs to (Resolve returned work to its final value) `CP-067`.

**The request** is "tell me whether this graph, or the relationships I supply, contains a cycle without running or changing anything."

**The goal** is a non-executing, non-mutating check that accepts an acyclic graph or relationship walk and fails visibly on a cycle.

**The observable outcome** is that a caller can check a graph or a supplied relationship walk for cycles without running or changing anything, and a cycle fails visibly.

1. An acyclic graph passes without executing, scheduling, or changing any step.
2. A cycle among declared dependencies fails visibly with an error instead of hanging or looping forever.
3. A caller can supply its own relationship walk over arbitrary steps; the same check applies, and a cycle in that walk fails visibly.
4. Without a supplied walk, pending results created outside the graph are leaves and add no relationships.
5. Returned work is not a declared relationship: a returned-work cycle is not found here and is handled by (Resolve returned work to its final value) `CP-067`.

**Where it fits.** Declaring the relationships is (Compose steps whose inputs are other steps' results) `CP-094`; seeing the shape is (Inspect a graph's shape and connections) `CP-088`; walking the graph deterministically is (Traverse and map graph relationships) `CP-099`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; returned-work cycles are (Resolve returned work to its final value) `CP-067`.

**Where it strains.** Validation checks relationships, not runtime behavior: returned work is not walked, so a returned-work cycle still fails during evaluation. A caller-supplied relationship walk is the caller's responsibility; validation checks it for cycles but does not repair or reorder it. Validation reports only whether a cycle exists and never runs or changes the graph.
