---
id: CP-066
type: capability
title: Evaluate a dependency graph
summary: Evaluate a dependency graph in dependency order within a concurrency bound, running shared steps once, reusing unchanged work, and resolving returned work to its final value.
date: 2026-12-18
status: current
---

# Evaluate a dependency graph

## Purpose

The engineer running a multi-step calculation uses this capability to run a requested dependency graph and get its final result; without it, ordering, shared execution, concurrency, and returned-work resolution must be hand-coded.

---

A caller asks for one result and expects the evaluation to follow dependencies: run reachable steps in dependency order within the caller's concurrency bound, run a shared step once, reuse unchanged work, and resolve returned work recursively to its final value for the root and for any dependent input. Failures and cycles surface visibly.

**The request** is "run these steps in dependency order and give me the final result."

**The goal** is an evaluation that runs each reachable step once in dependency order within the bound, gives dependents their inputs' final values, reuses unchanged work, and surfaces failures and cycles.

**The observable outcome** is that a caller can request one result and get its final value, with only reachable steps run, shared work done once, returned work resolved recursively, failures or cycles surfaced instead of hanging, and a concurrent evaluation rejected when it reaches a busy step.

1. Reachable steps run in dependency order within the declared concurrency bound, and a step with several dependencies receives all their final values.
2. A step several dependents consume runs once per evaluation and gives each the same result; an unchanged re-request runs no settled step again.
3. Returned pending work is resolved recursively to its final value for the root and for dependents; a failure inside returned work surfaces, and external pending work joins value-only.
4. A failure reaches the caller unchanged while dependents are cancelled and independent work continues through (Cancel only work that depends on a failure) `CP-076`.
5. A cycle fails visibly instead of hanging.
6. Concurrent pool evaluations do not share in-flight work: an evaluation that reaches a step already being evaluated by another pool evaluation rejects itself at that point, cancels its own pending work, leaves running work to finish, and keeps results it already settled; direct standalone runs do not claim steps.

**Where it fits.** Passing a future as an input is (Pass a future as an input to a step) `CP-094`; cancelling dependents of a failure is (Cancel only work that depends on a failure) `CP-076`; cancelling the evaluation is (Cancel an evaluation and its pending work) `CP-097`; selective re-evaluation is (Re-evaluate only changed steps and dependents) `CP-092`; forcing a full chain re-run is (Force a re-run of the full chain) `CP-104`; seeing the shape is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Parallelism stays inside one running program and is bounded, not distributed. "Runs once" and "reruns nothing" hold for an unchanged evaluation; a changed input invalidates affected work through (Re-evaluate only changed steps and dependents) `CP-092`. A concurrent evaluation that reaches a step another pool evaluation already owns is rejected; it does not wait for or share that step. Resolution belongs to evaluation, not the step's own result, and the library keeps no run record.
