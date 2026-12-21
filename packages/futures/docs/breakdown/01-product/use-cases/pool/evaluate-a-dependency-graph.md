---
id: CP-066
type: capability
title: Compose and evaluate a dependency graph
summary: Compose a graph by passing futures as inputs and evaluate it in dependency order within a concurrency bound, running shared steps once, reusing unchanged work, resolving returned work, and isolating failures.
date: 2026-12-18
status: current
---

# Compose and evaluate a dependency graph

## Purpose

The engineer running a multi-step calculation uses this capability to compose steps through future inputs and run the dependency graph to its final result; without it, ordering, shared execution, concurrency, dependency wiring, and failure isolation must be hand-coded.

---

A calculation splits into steps, and some need another step's result. Passing a future as an input declares that dependency and supplies its result in the input slot: a step with several future inputs depends on all of them, a future shared by several steps stays one node, an external pending result contributes only a value or failure, and declaring a dependency starts nothing. Evaluating a request runs reachable steps in dependency order within the caller's concurrency bound, runs a shared step once, reuses unchanged work, and resolves returned work recursively to its final value for the root and for any dependent input. A failure is never hidden or turned into a value: the error reaches the caller unchanged, dependents of a failed or cancelled step are cancelled transitively and never run, independent work continues, and the library leaves any overall judgment to the caller and keeps no execution history or audit.

**The request** is "compose these steps through their input futures and run them in dependency order to give me the final result."

**The goal** is an evaluation that follows declared dependencies, runs each reachable step once in dependency order within the bound, gives dependents their inputs' final values, reuses unchanged work, and surfaces failures and cycles.

**The observable outcome** is that a caller can wire steps through futures and request one result, get its final value, see a shared step run once, unchanged work reused, failures reach the caller unchanged while dependents cancel and independent work continues, and cycles fail instead of hanging.

1. Passing a future as an input makes the consuming step depend on it and supplies its result, including for several future inputs; a shared future stays one node, an external pending result stays value-only, and declaring a dependency starts nothing.
2. Reachable steps run in dependency order within the declared concurrency bound, a shared step runs once and gives each dependent the same result, returned pending work resolves recursively to its final value, and an unchanged evaluation reruns no settled step.
3. A failure reaches the caller unchanged and exposes no successful value; dependents of a failed or cancelled step are cancelled transitively and never run; independent work continues; no failure becomes a value, and the library keeps no execution history or audit.
4. A cycle fails visibly instead of hanging, and a cycle in returned work fails during evaluation.

**Where it fits.** Running one step alone is (Run and inspect one step on its own) `CP-093`; cancelling an evaluation is (Cancel an evaluation and its pending work) `CP-097`; selective or forced re-evaluation is (Control re-evaluation of a graph) `CP-092`; inspecting or validating the graph is (Inspect and validate a graph) `CP-088`; tracing a blocked dependent's cause is (Find the origin of a failure) `CP-105`.

**Where it strains.** Parallelism stays inside one running program and is bounded, not distributed. "Runs once" and "reruns nothing" hold for an unchanged evaluation; a changed input, cleared state, or forced rerun changes what runs through (Control re-evaluation of a graph) `CP-092`. Resolution belongs to evaluation, not the step's own result, and the library keeps no execution history or audit.
