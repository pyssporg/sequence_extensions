---
id: CP-091
type: capability
title: Change or reset one input of a built step
summary: Change or reset one named input of a built step by name, keeping its other inputs and connections, refusing names the step does not accept, and targeting one occurrence
date: 2026-12-17
status: current
---

# Change or reset one input of a built step

## Purpose

The engineer holding a built graph uses this capability to change or reset one named input of one step without rebuilding the graph or replacing its other inputs; without it, every parameter variation rebuilds the graph or overwrites the whole input set.

---

A built step may need one input changed without rebuilding the graph or replacing its other inputs. A caller can replace or reset one named input of one step occurrence, whether that input was supplied when the step was built or left at its default. Other inputs and connections stay as they were except the changed connection itself: a new dependency is honored and the old one dropped. An active change persists across later executions until replaced or reset; a reset restores that input's baseline. A name the step does not accept is refused, leaving the step unchanged. Changes may happen before, during, or after a run; a running attempt finishes with what it started with, and the next evaluation applies the new state through (Re-evaluate only the changed step and its dependents) `CP-092`.

**The request** is "change or reset this one named argument of this step by name, keeping its other arguments."

**The goal** is a named change or reset of one input, active until replaced or reset, restoring one baseline before, during, or after a run, and refusing invalid names unchanged.

**The observable outcome** is that one input of one occurrence is replaced or restored with other inputs intact, its connection follows any changed dependency, a persistent change applies on later evaluations, an invalid name changes nothing, a running attempt keeps what it started with, and siblings and shared upstream keep their own inputs.

1. A named change replaces the matching input, including an input left at its default, while other inputs stay unchanged; the new value may be a plain value or a pending result treated as a dependency.
2. A changed dependency computes a new connection; the new dependency is honored and the old one dropped, before, during, or after a run.
3. An active change applies on every execution and evaluation until replaced or another change replaces it.
4. A reset removes one named change: a supplied input returns to its construction baseline, a default returns to the function default, and a dependency is detached with the baseline restored.
5. An unaccepted name is rejected unchanged; a change or reset targets one occurrence only, siblings and shared upstream steps keep their own inputs, and the next evaluation applies the new state.

**Where it fits.** Building the graph is (Evaluate a dependency graph) `CP-066`; returned work is (Forward a pending result from a step) `CP-067`; reading is (Bound and inspect a result) `CP-068`; shape is (Inspect a graph's shape and connections) `CP-088`; re-evaluation is (Re-evaluate only the changed step and its dependents) `CP-092`.

**Where it strains.** A change or reset is per named input, not wholesale replacement; wholesale replacement stays a separate legacy surface in the package reference. A positional-only default with no existing positional slot cannot be addressed by name. Object contents stay caller-owned: mutations are visible and the library does not copy them. Swapping a dependency or resetting during a run takes effect on the next evaluation.
