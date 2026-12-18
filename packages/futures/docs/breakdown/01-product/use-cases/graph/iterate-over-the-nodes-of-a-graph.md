---
id: CP-102
type: capability
title: Iterate over the nodes of a graph
summary: Walk a graph's reachable nodes in dependency order, each once, deterministically, failing visibly on a cycle and running nothing.
date: 2026-12-18
status: current
---

# Iterate over the nodes of a graph

## Purpose

The engineer building tooling over a graph uses this capability to walk its reachable nodes in dependency order; without it, every consumer re-derives traversal, shared-node handling, and cycle detection by hand.

---

A graph of steps has nodes reached through their dependencies. Iteration visits each reachable node once, after its dependencies and in the order given, so shared nodes appear once and the same graph gives the same sequence; a cycle fails visibly instead of looping, and nothing runs.

**The request** is "walk these nodes in dependency order, using this way to find each node's dependencies."

**The goal** is each reachable node visited once after its dependencies, in a deterministic order, with nothing executed.

**The observable outcome** is that a caller can iterate over reachable nodes in dependency order, see a shared node once, choose the dependency lookup, and fail visibly on a cycle without executing or changing anything.

1. Each reachable node is yielded exactly once, after all of its dependencies, so leaves come first and a shared node is emitted once.
2. Node order and each node's dependency order are preserved, so the same inputs give the same sequence.
3. The caller supplies how dependencies are found, so iteration works for graph steps and arbitrary node objects alike.
4. A node reached again while still in progress fails visibly instead of looping, including across nested walks.
5. Iterating executes no step, resolves no returned work, schedules nothing, and changes nothing.

**Where it fits.** Retrieving the graph from a node is (Retrieve the graph from a node) `CP-103`; inspecting the graph's shape is (Inspect a graph's shape and connections) `CP-088`; validating it is (Validate a graph and reject cycles) `CP-098`; passing a future as an input is (Pass a future as an input to a step) `CP-094`; evaluating it is (Evaluate a dependency graph) `CP-066`.

**Where it strains.** Iteration follows the roots and dependency lookup it is given; it does not discover returned work, evaluate, schedule, or change anything. A cycle is reported, not repaired. The walk is live, not a stored snapshot; a change needs a fresh walk.
