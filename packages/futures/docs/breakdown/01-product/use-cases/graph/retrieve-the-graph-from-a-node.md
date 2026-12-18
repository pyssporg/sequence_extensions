---
id: CP-103
type: capability
title: Retrieve the graph from a node
summary: Retrieve information about a node's reachable graph, including its steps, order, and connections, without running anything and failing visibly on a cycle.
date: 2026-12-18
status: current
---

# Retrieve the graph from a node

## Purpose

The engineer holding a built step uses this capability to retrieve information about the graph reachable from that step; without it, understanding what will run means tracing dependencies by hand or running the graph.

---

A built step can be the starting point for understanding the graph it belongs to. The caller receives information about the graph reachable from that step, including its steps, their dependency order, and their connections; retrieving it runs nothing and fails visibly on a cycle.

**The request** is "tell me about the graph reachable from this node."

**The goal** is information about the graph reachable from one node, with nothing executed.

**The observable outcome** is that a caller can retrieve information about a node's reachable graph, including its steps, order, and connections, and fail visibly on a cycle without running or changing anything.

1. The returned information covers every reachable step, their dependency order, and the connections between them.
2. Connections recorded when a step returned another step appear once known; external pending results stay outside the graph.
3. Retrieving executes no step, resolves no returned work, starts no evaluation, and changes nothing.
4. A change to the graph appears on the next retrieval; a cycle fails visibly instead of hanging.

**Where it fits.** Iterating over the nodes is (Iterate over the nodes of a graph) `CP-102`; inspecting a structured view of the shape and connections is (Inspect a graph's shape and connections) `CP-088`; validating the graph is (Validate a graph and reject cycles) `CP-098`; passing a future as an input is (Pass a future as an input to a step) `CP-094`; evaluating the graph is (Evaluate a dependency graph) `CP-066`.

**Where it strains.** Retrieval reports what the graph currently has declared or recorded; it does not resolve returned work, execute, or change anything. The view is a snapshot, not a live watch, so a change needs a fresh retrieval.
