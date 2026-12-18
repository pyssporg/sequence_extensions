---
id: CP-099
type: capability
title: Traverse and map graph relationships
summary: Walk a graph deterministically to list reachable steps in dependency order and map each step to its direct dependencies, once per shared step, excluding outside pending results and failing visibly on a cycle.
date: 2026-12-18
status: current
---

# Traverse and map graph relationships

## Purpose

The engineer building tooling over a graph uses this capability to get a deterministic dependency-ordered walk and a step-to-dependencies map; without it, tooling re-derives order and relationships by hand.

---

Tooling such as inspection, visualization, or scheduling needs every reachable step in dependency order with dependencies before dependents, and each step mapped to the steps it directly depends on. A caller can walk from one root or an ordered list of roots; dependency order is preserved, a step shared by several dependents is visited once and emitted at its join, and the same graph gives the same order every time. A pending result created outside the graph is not a graph step: it is omitted from the step-to-dependencies map and is a leaf in a caller's own walk.

**The request** is "give me the graph's steps in dependency order and tell me which steps each step directly depends on."

**The goal** is a deterministic dependency-ordered walk from the given roots and a map from each reachable step to its direct graph dependencies, with shared steps once and outside pending results kept out of the map.

**The observable outcome** is that a caller can get a stable dependency order and a direct-dependency map from a graph, visiting shared steps once and treating outside pending results as outside the graph.

1. A traversal yields each reachable step exactly once, after all its dependencies, starting from roots walked in order.
2. A step's dependencies keep their order, so the same graph gives the same walk every time.
3. A step shared by several dependents (a diamond) is visited once and emitted at the join, not once per path.
4. A map pairs every reachable step with the steps it directly depends on and omits pending results created outside the graph; in a caller-supplied walk those outside results are leaves with no deeper relationships.
5. A cycle fails the walk visibly instead of recursing forever.

**Where it fits.** Declaring the graph is (Compose steps whose inputs are other steps' results) `CP-094`; rejecting a cycle up front is (Validate a graph and reject cycles) `CP-098`; seeing the rendered shape and connections is (Inspect a graph's shape and connections) `CP-088`; evaluating in dependency order is (Evaluate a dependency graph) `CP-066`.

**Where it strains.** The walk reports relationships already declared or supplied; it never executes, resolves, or mutates a step. Outside pending results stay outside the map and are at most leaves in a caller's own walk. A cycle fails the walk rather than yielding a partial order; validate separately before relying on an order.
