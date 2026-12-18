---
id: CP-091
type: capability
title: Change or reset one input of a step
summary: Change or reset one named input of one step occurrence, keeping its other inputs and connections and restoring its baseline.
date: 2026-12-18
status: current
---

# Change or reset one input of a step

## Purpose

The engineer holding a built step uses this capability to change or reset one named input of one occurrence without rebuilding the graph; without it, every variation rebuilds the graph or overwrites all inputs.

---

A built step may need one input changed without rebuilding it or replacing its other inputs. A caller can replace or reset one named input of one occurrence, whether it was supplied at build time or left at its default. Other inputs and connections stay as they were, except that a changed dependency is honored and the old one dropped. An active change persists across executions until replaced or reset; a reset restores that input's baseline and leaves the step's run state as it is. An unaccepted name is refused and leaves the step unchanged. A change or reset may happen before, during, or after a run: a running attempt finishes with what it started with, and every later standalone run or graph evaluation uses the new state; a graph evaluation re-runs the affected path through (Re-evaluate only changed steps and dependents) `CP-092`.

**The request** is "change or reset this named input of this step, keeping its other inputs."

**The goal** is that one occurrence's named input changes or resets, stays active until replaced or reset, and restores its baseline, while an unaccepted name is refused unchanged.

**The observable outcome** is that a caller can replace or reset one input of one occurrence without disturbing its siblings or shared upstream, see its connection follow a changed dependency, and have later standalone runs and graph evaluations use the new state while a running attempt keeps what it started with.

1. A named change replaces the matching input, including one left at its default, while other inputs stay unchanged; the new value may be plain or a pending result treated as a dependency.
2. A changed dependency creates a new connection: the new dependency is honored and the old one dropped, before, during, or after a run.
3. An active change applies on every execution and evaluation until replaced or reset; a standalone run always executes fresh with the current arguments.
4. A reset removes one named change: a supplied input returns to its construction baseline, a default to its declared default, and a dependency is detached with its baseline restored.
5. An unaccepted name is refused unchanged; a change or reset targets one occurrence only, so siblings and shared upstream keep their inputs, and the next standalone run or graph evaluation applies the new state.

**Where it fits.** Building the graph is (Compose steps whose inputs are other steps' results) `CP-094`; evaluating it is (Evaluate a dependency graph) `CP-066`; a step's own result is (Return exactly what the step produced) `CP-095`; reading it is (Wait for and inspect a step's own result) `CP-068`; its shape is (Inspect a graph's shape and connections) `CP-088`; re-evaluation is (Re-evaluate only changed steps and dependents) `CP-092`; clearing its run state instead of an input is (Reset a step's run state) `CP-101`.

**Where it strains.** A change or reset is per named input, not wholesale replacement. An input with no name and no existing slot cannot be addressed by name. Object contents stay caller-owned: mutations are visible and the library does not copy them. Swapping a dependency or resetting during a run takes effect only on the next execution or evaluation.
