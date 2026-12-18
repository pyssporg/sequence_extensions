---
id: CP-094
type: capability
title: Compose steps whose inputs are other steps' results
summary: Declare steps whose inputs are other steps' results, including multi-input, shared, and outside pending inputs as value-only, without running anything.
date: 2026-12-18
status: current
---

# Compose steps whose inputs are other steps' results

## Purpose

The engineer building a calculation uses this capability to declare steps that consume other steps' results as a graph; without it, ordering and shared inputs must be hand-coded.

---

A calculation splits into steps, and some need another step's result before they can run. Passing another step as an input declares that dependency: a step may take several step inputs, a shared step is one step in the graph, and an outside pending result contributes only a value or failure, never a step or connection. Declaring runs and schedules nothing.

**The request** is "let this step take another step's result as an input, and show me which steps depend on which before I run anything."

**The goal** is a declared graph whose input steps are known, with multi-step dependencies, shared steps, and value-only outside pending results, starting no work.

**The observable outcome** is that a caller can declare multi-input and shared dependencies, keep outside pending results value-only, and know that composing runs nothing.

1. A step whose body takes another step as input depends on it and expects that result in its slot.
2. A step with several step inputs depends on all of them and has a slot for each result.
3. The same step passed to several dependents is one shared step, not a copy per dependent.
4. An outside pending result used as an input supplies a value or failure only; it never becomes a step or connection.
5. Composing declares relationships only: it executes no body, starts no evaluation, and schedules nothing.

**Where it fits.** Inspecting the shape is (Inspect a graph's shape and connections) `CP-088`; validating the relationships is (Validate a graph and reject cycles) `CP-098`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; changing an input is (Change or reset one input of a step) `CP-091`.

**Where it strains.** Composition declares relationships; it does not evaluate, schedule, or bound anything — evaluation and concurrency belong to (Evaluate a dependency graph) `CP-066`. A cycle is not prevented by construction; validation is (Validate a graph and reject cycles) `CP-098`, and a cyclic graph fails visibly when inspected or evaluated. An outside pending result stays outside the declared shape and is the caller's responsibility. Composing does not merge bounds or records from input steps, and runs nothing until an evaluation or standalone run asks.
