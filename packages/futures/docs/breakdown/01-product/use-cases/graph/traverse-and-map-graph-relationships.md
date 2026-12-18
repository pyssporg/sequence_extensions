---
id: CP-099
type: capability
title: Traverse and map graph relationships
summary: Walk a graph deterministically in dependency order and map each reachable step to its direct dependencies, failing visibly on a cycle.
date: 2026-12-18
status: current
---

# Traverse and map graph relationships

## Purpose

The engineer building tooling over a graph uses this capability to get a deterministic dependency-ordered walk and a step-to-dependencies map; without it, tooling re-derives order and relationships by hand.

---

Tooling needs every reachable step in dependency order, dependencies before dependents, and each step mapped to its direct dependencies. A walk starts from one root or an ordered list of roots, preserves dependency order, visits a shared step once at its join, and gives the same graph the same order every time. An outside pending result is not a graph step: it is omitted from the map and is a leaf in a caller's own walk.

**The request** is "give me the graph's steps in dependency order and tell me which steps each step directly depends on."

**The goal** is a deterministic dependency-ordered walk from the given roots and a direct-dependency map per reachable step, with shared steps once and outside pending results kept out.

**The observable outcome** is that a caller can get a stable dependency order and a direct-dependency map, visiting shared steps once and treating outside pending results as outside the graph.

1. A traversal yields each reachable step exactly once, after all its dependencies, starting from roots walked in order.
2. A step's dependencies keep their order, so the same graph gives the same walk every time.
3. A step shared by several dependents (a diamond) is visited once and emitted at the join, not once per path.
4. A map pairs each reachable step with its direct dependencies and omits outside pending results; in a caller-supplied walk those results are leaves with no deeper relationships.
5. A cycle fails the walk visibly instead of recursing forever.

**Where it fits.** Declaring the graph is (Compose steps whose inputs are other steps' results) `CP-094`; rejecting a cycle up front is (Validate a graph and reject cycles) `CP-098`; seeing the rendered shape is (Inspect a graph's shape and connections) `CP-088`; evaluating in dependency order is (Evaluate a dependency graph) `CP-066`.

**Where it strains.** The walk reports relationships already declared or supplied; it never executes, resolves, or mutates a step. Outside pending results stay outside the map and are at most leaves in a caller's own walk. A cycle fails the walk rather than yielding a partial order; validate separately before relying on an order.
