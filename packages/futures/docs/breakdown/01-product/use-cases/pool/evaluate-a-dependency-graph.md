---
id: CP-066
type: capability
title: Evaluate a dependency graph
summary: Run a requested graph in dependency order, overlap independent branches within a concurrency bound, run a shared step once per evaluation, reuse an unchanged evaluation, and fail a cycle visibly.
date: 2026-12-18
status: current
---

# Evaluate a dependency graph

## Purpose

The engineer running a multi-step calculation uses this capability to run a requested dependency graph and get its final result; without it, ordering, shared execution, and concurrency must be hand-coded.

---

A caller asks for one result and expects the evaluation to follow the graph's dependencies: run only reachable steps, overlap independent branches within the caller's bound, run a shared step once, and return the resolved result. Returned work is resolved by the evaluation through (Resolve returned work to its final value) `CP-067`. Re-requesting an unchanged evaluation reuses settled work; changing an input leads to (Re-evaluate only changed steps and dependents) `CP-092`. A cycle fails visibly instead of hanging.

**The request** is "run these steps in dependency order and give me the final result."

**The goal** is an evaluation that runs each requested step once, gives every step its dependencies' results, overlaps independent branches within the caller's bound, and reuses an unchanged evaluation.

**The observable outcome** is that a caller can request one result and get it with only reachable steps run, bounded overlap of independent branches, shared work done once, and an unchanged re-request running nothing.

1. A graph with several dependency layers returns the final value, and a step with several dependencies receives all their values.
2. Independent branches can overlap, but no more steps run at once than the declared bound.
3. Requesting one result evaluates only steps reachable from it; unreached steps never run.
4. A step several dependents consume runs once per evaluation and gives each the same value.
5. A cycle fails visibly instead of hanging, and re-requesting an unchanged evaluation runs no settled step again.

**Where it fits.** Composing the graph is (Compose steps whose inputs are other steps' results) `CP-094`; resolving returned work is (Resolve returned work to its final value) `CP-067`; seeing the shape and recorded returned connections is (Inspect a graph's shape and connections) `CP-088`; reading a step is (Wait for and inspect a step's own result) `CP-068`; cancelling only dependents of a failure is (Cancel only work that depends on a failure) `CP-076`; cancelling the evaluation is (Cancel an evaluation and its pending work) `CP-097`; selective re-evaluation is (Re-evaluate only changed steps and dependents) `CP-092`; bounding attempts is (Set retry and time limits on a step) `CP-090`.

**Where it strains.** Parallelism stays inside one running program and is bounded, not distributed. Independent roots overlap only when all are in flight before the first result is read; reading them one at a time runs them one at a time. "Runs once" and "reruns nothing" hold for an unchanged evaluation; a changed input invalidates affected work through (Re-evaluate only changed steps and dependents) `CP-092`. Returned work is resolved by the evaluation, not by the step's own result. The library keeps no run record.
