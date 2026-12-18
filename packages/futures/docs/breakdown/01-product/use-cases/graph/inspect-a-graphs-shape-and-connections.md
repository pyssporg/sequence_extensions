---
id: CP-088
type: capability
title: Inspect a graph's shape and connections
summary: Inspect a graph's reachable steps, order, roots, connections, and dependents without running it.
date: 2026-12-18
status: current
---

# Inspect a graph's shape and connections

## Purpose

The engineer building tooling around a graph uses this capability to see its steps, order, connections, and dependents before anything runs; without it, inspection means running the graph or re-deriving its wiring by hand.

---

A caller holding a built graph may need its shape — steps, evaluation order, roots, connections, and dependents — for a preview, pre-flight check, or layout. The view is read-only and starts no work. It reports declared connections plus the returned connection recorded when a step returns another step in the graph, even while that returned work is pending. Outside pending results stay hidden, and steps with duplicate names stay distinguishable.

**The request** is "show me this graph's steps, order, roots, connections, and dependents without running it."

**The goal** is a read-only view of every reachable step, its evaluation order, roots, connections by kind, and dependents, starting no work.

**The observable outcome** is that a caller can read the graph's steps, order, roots, connections, and dependents as readable text or structured data, including recorded returned connections, with nothing executed.

1. The view reports every reachable step in evaluation order, the graph's roots, every connection with its kind, and each step's dependents, in both readable text and structured data.
2. Viewing runs no step, resolves no returned work, and starts no evaluation.
3. A returned connection appears once the step returns it, even while that work is pending; a fresh view after re-evaluation shows the latest one.
4. Outside pending results never appear, duplicate names stay distinguishable, and a cycle fails visibly instead of hanging.

**Where it fits.** Building the graph is (Compose steps whose inputs are other steps' results) `CP-094`; validating it is (Validate a graph and reject cycles) `CP-098`; mapping its relationships is (Traverse and map graph relationships) `CP-099`; running it is (Evaluate a dependency graph) `CP-066`; resolving returned work is (Resolve returned work to its final value) `CP-067`; changing an input is (Change or reset one input of a step) `CP-091`; re-running affected steps is (Re-evaluate only changed steps and dependents) `CP-092`.

**Where it strains.** The view shows only what the graph has declared or already recorded: it never resolves returned work, and a change needs a fresh view. It is not a live watch.
