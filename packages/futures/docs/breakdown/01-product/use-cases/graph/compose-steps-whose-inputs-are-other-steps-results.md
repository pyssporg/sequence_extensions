---
id: CP-094
type: capability
title: Compose steps whose inputs are other steps' results
summary: Declare steps whose inputs are other steps' results, keeping a shared step as one node, outside pending inputs value-only, and running nothing.
date: 2026-12-18
status: current
---

# Compose steps whose inputs are other steps' results

## Purpose

The engineer building a calculation uses this capability to declare steps that consume other steps' results as a graph; without it, ordering and shared inputs must be hand-coded.

---

A calculation splits into steps, and some need another step's result. Passing a step as an input declares that dependency; a shared step is one node in the graph, an external pending result contributes only a value or failure, and composing starts nothing.

**The request** is "let this step take another step's result as an input, and show which steps depend on which before anything runs."

**The goal** is a declared graph of steps and dependencies, with shared steps kept as one node and external pending results kept value-only.

**The observable outcome** is that a caller can declare shared and multi-input dependencies, keep external pending results value-only, and know that composing runs nothing.

1. Passing a step as an input declares a dependency and gives the dependent that step's result in its input slot.
2. A step with several step inputs depends on all of them and has a slot for each result.
3. The same step passed to several dependents is one shared node, not a copy.
4. An external pending result used as an input supplies only a value or failure; it never becomes a step or connection.
5. Composing declares relationships only: it executes no body, starts no evaluation, and schedules nothing.

**Where it fits.** Inspecting the graph is (Inspect a graph's shape and connections) `CP-088`; validating its relationships is (Validate a graph and reject cycles) `CP-098`; evaluating it is (Evaluate a dependency graph) `CP-066`; overwriting an input is (Overwrite one input of a step) `CP-091`.

**Where it strains.** Composition declares relationships; it does not evaluate, schedule, or bound anything. A cycle is not prevented by construction: validation is (Validate a graph and reject cycles) `CP-098`, and a cyclic graph fails visibly when inspected or evaluated. An external pending result stays outside the graph and is the caller's responsibility.
