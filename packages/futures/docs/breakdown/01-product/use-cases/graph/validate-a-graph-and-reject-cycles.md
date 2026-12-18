---
id: CP-098
type: capability
title: Validate a graph and reject cycles
summary: Check a graph or supplied relationships for cycles without executing or mutating anything, failing visibly on a cycle.
date: 2026-12-18
status: current
---

# Validate a graph and reject cycles

## Purpose

The engineer checking a graph before evaluation uses this capability to prove it has no cycle without running it; without it, a cycle surfaces only during execution or by hand-tracing connections.

---

A caller may need to know before evaluating whether a graph is acyclic, or hold arbitrary steps and want the same check over supplied relationships. Validation walks reachable steps and relationships without executing, scheduling, or changing any step; by default it follows declared dependencies with outside pending results as leaves, or accepts a caller-supplied walk. Reaching an already-exploring step is a cycle and fails visibly; returned work is not declared, and a returned-work cycle belongs to (Resolve returned work to its final value) `CP-067`.

**The request** is "tell me whether this graph, or the relationships I supply, contains a cycle without running or changing anything."

**The goal** is a non-executing, non-mutating check that accepts an acyclic graph or relationship walk and fails visibly on a cycle.

**The observable outcome** is that a caller can check a graph or supplied relationship walk for cycles without running or changing anything, and a cycle fails visibly.

1. An acyclic graph passes without executing, scheduling, or changing any step.
2. A cycle among declared dependencies fails visibly with an error instead of hanging or looping forever.
3. A caller-supplied walk over arbitrary steps gets the same check, and a cycle in it fails visibly.
4. Without a supplied walk, outside pending results are leaves and add no relationships.
5. A returned-work cycle is not found here and is handled by (Resolve returned work to its final value) `CP-067`.

**Where it fits.** Declaring the relationships is (Compose steps whose inputs are other steps' results) `CP-094`; seeing the shape is (Inspect a graph's shape and connections) `CP-088`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; returned-work cycles are (Resolve returned work to its final value) `CP-067`.

**Where it strains.** Validation checks relationships, not runtime behavior: a returned-work cycle still fails during evaluation. A caller-supplied walk is the caller's responsibility; validation checks it for cycles but does not repair or reorder it, reports only whether a cycle exists, and never runs or changes the graph.
