---
id: CP-066
type: capability
title: Evaluate a dependency graph
summary: Run a requested dependency graph in dependency order, overlap independent branches, run a shared step once per evaluation, and fail a cycle visibly
date: 2026-12-17
status: current
---

# Evaluate a dependency graph

## Purpose

The engineer running a multi-step calculation uses this capability to evaluate steps whose inputs are other steps' results; without it, ordering, shared work, and waiting must be hand-coded.

---

A calculation splits into steps, and some steps need the results of others before they start. The caller asks for one final result and expects the evaluation to follow the declared dependencies, overlap independent branches, run only the steps that result needs, and run a shared step once per evaluation. Re-requesting an unchanged evaluation does not run a settled step again; changing an input is a new evaluation path: (Change or reset one input of a built step) `CP-091`, followed by (Re-evaluate only the changed step and its dependents) `CP-092`. Before evaluating, a caller can check a graph for a cycle without starting work or changing the graph, and a cycle fails visibly instead of hanging.

**The request** is "run these steps in dependency order and give me the final result."

**The goal** is an evaluation in which every requested step runs once, each step receives its dependencies' results, independent branches overlap within the caller's concurrency bound, and a cycle fails instead of hanging.

**The observable outcome** is that the final step returns the expected value, a step with several dependencies receives all their values, independent branches can overlap, steps outside the requested graph never run, a shared step runs once per evaluation, a cycle reports an error, and an unchanged re-request runs nothing again.

1. A graph with several dependency layers returns the final computed value, and a step with more than one dependency receives every resolved value.
2. Independent branches can overlap, and the number of steps running at once never exceeds the declared concurrency bound.
3. Requesting one result evaluates only the steps reachable from it; steps no request reaches never run.
4. A step consumed by several dependents runs once for that evaluation, and each dependent receives the same value.
5. A cycle fails visibly instead of hanging, a cycle check reports it without executing or changing the graph, and re-requesting the same unchanged evaluation runs no settled step again.

**Where it fits.** A step may hand back another pending result (Forward a pending result from a step) `CP-067`; waiting or inspecting a value is (Bound and inspect a result) `CP-068`; changing an input is (Change or reset one input of a built step) `CP-091`, and re-running only affected steps is (Re-evaluate only the changed step and its dependents) `CP-092`; bounding one step's attempts is (Set retry and time limits on a step) `CP-090`.

**Where it strains.** Parallelism stays inside one running program and is bounded, not distributed. Independent roots overlap only when they are all in flight before the first result is read; reading one root at a time runs them one at a time. "Runs once" and "reruns nothing" hold for an unchanged evaluation; a changed input invalidates affected work as (Re-evaluate only the changed step and its dependents) `CP-092` describes. The library keeps no run record.
