---
id: CP-094
type: capability
title: Pass a future as an input to a step
summary: Pass another step's future as an input so the step depends on its result; a shared future stays one node, external pending inputs stay value-only, and nothing runs.
date: 2026-12-18
status: current
---

# Pass a future as an input to a step

## Purpose

The engineer building a calculation uses this capability to pass another step's future as an input; without it, the caller must resolve results and coordinate ordering by hand.

---

A calculation splits into steps, and some need another step's result. Passing a future as an input declares that dependency and supplies its result in the input slot; a future shared by several steps stays one node, an external pending result contributes only a value or failure, and passing a future starts nothing.

**The request** is "pass another step's future as an input to this step."

**The goal** is a step that consumes another step's future as an input, with the dependency recorded and no work started.

**The observable outcome** is that a caller can pass futures as inputs, keep a shared future as one node and external pending results value-only, while nothing executes.

1. Passing a future as an input makes the consuming step depend on that future's result and gives it that result in the input slot.
2. A step with several future inputs depends on all of them and has a slot for each result.
3. The same future passed to several dependents is one shared node, not a copy.
4. An external pending result used as an input supplies only a value or failure; it never becomes a step or connection.
5. Passing a future declares a dependency only: it executes no body, starts no evaluation, and schedules nothing.

**Where it fits.** Iterating over the resulting graph's nodes is (Iterate over the nodes of a graph) `CP-102`; inspecting its shape and connections is (Inspect a graph's shape and connections) `CP-088`; validating its relationships is (Validate a graph and reject cycles) `CP-098`; evaluating it is (Evaluate a dependency graph) `CP-066`; overwriting an input is (Overwrite one input of a step) `CP-091`.

**Where it strains.** Passing a future declares a dependency; it does not evaluate, schedule, or bound anything. A cycle is not prevented by passing futures: validation is (Validate a graph and reject cycles) `CP-098`, and a cyclic graph fails visibly when inspected or evaluated. An external pending result stays outside the graph and is the caller's responsibility.
