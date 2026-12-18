---
title: Graph relationships
summary: The capabilities a program calls to iterate over a graph's nodes, retrieve the graph from a node, inspect its shape and connections, validate it, and find the origin of a failure
---

# Graph relationships

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-088** [Inspect a graph's shape and connections](inspect-a-graphs-shape-and-connections.md) — Inspect a graph's reachable steps, order, roots, connections, and dependents without running it, deterministically and failing visibly on a cycle.
- **CP-098** [Validate a graph and reject cycles](validate-a-graph-and-reject-cycles.md) — Check a graph for cycles without executing or mutating anything, failing visibly on a cycle and passing an acyclic graph.
- **CP-102** [Iterate over the nodes of a graph](iterate-over-the-nodes-of-a-graph.md) — Walk a graph's reachable nodes in dependency order, each once, deterministically, failing visibly on a cycle and running nothing.
- **CP-103** [Retrieve the graph from a node](retrieve-the-graph-from-a-node.md) — Retrieve information about a node's reachable graph, including its steps, order, and connections, without running anything and failing visibly on a cycle.
- **CP-105** [Find the origin of a failure](find-the-origin-of-a-failure.md) — From a node that did not run, find the failed step and error behind its cancellation, or learn that no dependency failure caused it.
<!-- pb:index:end -->
