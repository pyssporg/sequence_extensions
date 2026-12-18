---
id: CP-098
type: capability
title: Validate a graph and reject cycles
summary: Check a graph for cycles without executing or mutating anything, failing visibly on a cycle and passing an acyclic graph.
date: 2026-12-18
status: current
---

# Validate a graph and reject cycles

## Purpose

The engineer checking a graph before evaluation uses this capability to prove it has no cycle without running it; without it, a cycle surfaces only during execution or by hand-tracing connections.

---

A caller may need to know before evaluating whether a graph is acyclic. Validation walks relationships without executing, scheduling, or changing any step; an acyclic graph passes and a cycle fails visibly instead of hanging.

**The request** is "tell me whether this graph contains a cycle without running or changing anything."

**The goal** is a non-executing, non-mutating cycle check that accepts an acyclic graph and fails visibly on a cycle.

**The observable outcome** is that a caller can check a graph for cycles without running or changing anything, see an acyclic graph pass, and see a cycle fail visibly.

1. An acyclic graph passes without executing, scheduling, or changing any step.
2. A cycle among declared dependencies fails visibly instead of hanging or looping forever.
3. Validation checks relationships only; it does not repair, reorder, or run the graph.
4. An external pending result is a leaf and adds no relationship; a cycle in returned work is not found here and fails during evaluation through (Evaluate a dependency graph) `CP-066`.

**Where it fits.** Passing a future as an input is (Pass a future as an input to a step) `CP-094`; iterating over the nodes is (Iterate over the nodes of a graph) `CP-102`; seeing the shape is (Inspect a graph's shape and connections) `CP-088`; evaluating the graph is (Evaluate a dependency graph) `CP-066`.

**Where it strains.** Validation checks relationships, not runtime behavior: a cycle in returned work still fails during evaluation. It reports only whether a cycle exists and never runs or changes the graph.
