---
id: CP-088
type: capability
title: Inspect and validate a graph
summary: Inspect a node's reachable graph — steps in dependency order, roots, connections, and dependents — and validate declared dependencies without running or changing anything; deterministic, failing visibly on a cycle.
date: 2026-12-18
status: current
---

# Inspect and validate a graph

## Purpose

The engineer building tooling around a graph uses this capability to see a node's reachable graph and prove it is acyclic before anything runs; without it, inspection and cycle checking mean running the graph or tracing dependencies by hand.

---

A caller holding a built node may need its reachable graph for a preview, pre-flight check, or layout, or may need to know before evaluating whether that graph is acyclic. The view is read-only, deterministic, and starts no work: from any node or set of roots it reports every reachable step once in dependency order, its roots, connections, and dependents, keeps duplicate names distinguishable, and shows only what is declared or already recorded, so resolving a step can reveal a connection the view did not show before. Validation checks declared relationships only, passes an acyclic graph, and fails visibly on a cycle instead of hanging; a cycle in returned work is not found here and fails during evaluation instead.

**The request** is "show me this node's reachable graph, its order and connections, and tell me whether its declared dependencies contain a cycle without running or changing anything."

**The goal** is a deterministic, read-only view of a node's reachable graph and a non-executing, non-mutating cycle check.

**The observable outcome** is that a caller can inspect the reachable steps, order, roots, connections, and dependents, and validate declared dependencies without running or changing anything, with an acyclic graph passing and a cycle failing visibly instead of hanging.

1. From a node or set of roots, the view reports every reachable step once in dependency order, its roots, connections, and dependents; a shared node appears once, and the same graph gives the same view with duplicate names distinguishable.
2. Viewing is read-only: it runs no step, resolves no returned work, starts no evaluation, and mutates, repairs, or reorders nothing.
3. A connection recorded when a resolved step returned another step appears in later views and is absent before; an external pending result stays outside the view, and a change needs a fresh view rather than a live watch.
4. Validation passes an acyclic graph without executing, scheduling, or mutating anything and fails visibly on a cycle among declared dependencies.
5. A cycle in returned work is not found by inspection or validation; it fails during evaluation through (Compose and evaluate a dependency graph) `CP-066`.

**Where it fits.** Composing and evaluating the graph is (Compose and evaluate a dependency graph) `CP-066`; re-evaluation is (Control re-evaluation of a graph) `CP-092`; resolving a step alone is (Run and inspect one step on its own) `CP-093`; tracing a blocked dependent's cause is (Find the origin of a failure) `CP-105`.

**Where it strains.** The view shows only what the graph has declared or already recorded: it never resolves returned work, so a connection only appears after evaluation or a standalone run has resolved the step through (Compose and evaluate a dependency graph) `CP-066` or (Run and inspect one step on its own) `CP-093`. It is a snapshot, not a live watch; validation reports whether a cycle exists and never runs, repairs, or changes the graph.
