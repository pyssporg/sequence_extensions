---
id: CP-094
type: capability
title: Compose steps whose inputs are other steps' results
summary: Declare steps whose inputs are other steps' results, owning dependencies, multi-input and shared steps, and outside pending results as value-only, without running anything.
date: 2026-12-18
status: current
---

# Compose steps whose inputs are other steps' results

## Purpose

The engineer building a calculation uses this capability to declare steps that consume other steps' results as a graph; without it, ordering and shared inputs must be hand-coded.

---

A calculation splits into steps, and some steps need another step's result before they can run. Passing another step as an input declares that dependency: the input step is a dependency of the consuming step, and the consuming step takes its result as an input. A step may take several step inputs; the same step shared by several dependents is one step in the graph; and a pending result created outside the graph may be an input that contributes only a value or failure and never becomes a step or connection. Declaring a step and its inputs runs and schedules nothing. Inspecting the declared shape is (Inspect a graph's shape and connections) `CP-088`, and changing an input later is (Change or reset one input of a step) `CP-091`.

**The request** is "let this step take another step's result as an input, and show me which steps depend on which before I run anything."

**The goal** is a declared graph of steps and dependencies in which every input step is known, a step can depend on several steps or be shared, outside pending results stay value-only, and declaration starts no work.

**The observable outcome** is that a caller can declare multi-input and shared dependencies, keep outside pending results value-only, and know that composing runs nothing.

1. A step whose body takes another step as input depends on that step, and the consuming step expects the input step's result in that slot.
2. A step with several step inputs depends on all of them and has a slot for each input step's result.
3. The same step passed to several dependents is one shared step in the graph, not a copy per dependent.
4. A pending result created outside the graph as an input supplies a value or failure only; it never becomes a step or declared connection.
5. Composing steps declares relationships only: it executes no body, starts no evaluation, and schedules nothing.

**Where it fits.** Inspecting the declared shape is (Inspect a graph's shape and connections) `CP-088`; validating the relationships is (Validate a graph and reject cycles) `CP-098`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; a step's own result is (Return exactly what the step produced) `CP-095`; resolving returned work is (Resolve returned work to its final value) `CP-067`; changing an input is (Change or reset one input of a step) `CP-091`.

**Where it strains.** Composition declares relationships; it does not evaluate, schedule, or bound anything — evaluation and its concurrency belong to (Evaluate a dependency graph) `CP-066`. A cycle is not prevented by construction; validation is (Validate a graph and reject cycles) `CP-098`, and a cyclic graph fails visibly when inspected or evaluated. An outside pending result stays outside the declared shape and is the caller's responsibility. Composing does not merge bounds or records from input steps, and it runs no step until an evaluation or standalone run asks.
