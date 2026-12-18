---
id: CP-088
type: capability
title: Inspect a graph's shape and connections
summary: Inspect a graph's reachable steps, order, roots, connections, and dependents without running it, deterministically and failing visibly on a cycle.
date: 2026-12-18
status: current
---

# Inspect a graph's shape and connections

## Purpose

The engineer building tooling around a graph uses this capability to see its steps, order, connections, and dependents before anything runs; without it, inspection means running the graph or re-deriving its wiring by hand.

---

A caller holding a built graph may need its shape for a preview, pre-flight check, or layout. The view is read-only, deterministic, and starts no work; it includes connections recorded when a resolved step returned another step, so resolving a step can reveal a connection the view did not show before. It keeps duplicate names distinguishable and fails visibly on a cycle.

**The request** is "show me this graph's steps, order, roots, connections, and dependents without running it."

**The goal** is a deterministic, read-only view of every reachable step, its order, roots, connections, and dependents, starting no work.

**The observable outcome** is that a caller can read the graph's steps, order, roots, connections, and dependents, including connections revealed when a step resolved to another step, with nothing executed and a cycle failing visibly.

1. The view reports every reachable step in dependency order, roots, connections, and each step's dependents.
2. Viewing runs no step, resolves no returned work, and starts no evaluation.
3. A step that resolves to another step adds that connection to later views; it is absent before resolution, and an external pending result stays outside the view.
4. The same graph gives the same view, duplicate names remain distinguishable, and a cycle fails visibly instead of hanging.

**Where it fits.** Passing a future as an input is (Pass a future as an input to a step) `CP-094`; iterating over the nodes is (Iterate over the nodes of a graph) `CP-102`; retrieving the graph from a node is (Retrieve the graph from a node) `CP-103`; validating it is (Validate a graph and reject cycles) `CP-098`; resolving steps by evaluation is (Evaluate a dependency graph) `CP-066`; overwriting an input is (Overwrite one input of a step) `CP-091`; re-running affected steps is (Re-evaluate only changed steps and dependents) `CP-092`.

**Where it strains.** The view shows only what the graph has declared or already recorded: it never resolves returned work, so a connection only appears after evaluation or a standalone run has resolved the step through (Evaluate a dependency graph) `CP-066` or (Run one step on its own) `CP-093`. A change needs a fresh view; it is not a live watch.
