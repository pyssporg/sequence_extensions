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

A built step may need one input changed without rebuilding it or replacing its others, whether supplied at build time or left at its default. Other inputs and connections stay unchanged except that a changed dependency is honored and the old dropped; a change or reset may happen before, during, or after a run, and a graph evaluation re-runs the affected path through (Re-evaluate only changed steps and dependents) `CP-092`.

**The request** is "change or reset this named input of this step, keeping its other inputs."

**The goal** is that one occurrence's named input changes or resets until replaced or reset, with an unaccepted name refused unchanged.

**The observable outcome** is that a caller can replace or reset one occurrence's input without disturbing siblings or shared upstream, and later runs and evaluations use the new state while a running attempt keeps what it started with.

1. A named change replaces the matching input, including a default, while others stay unchanged; a plain value or a pending result may be supplied, the latter a dependency.
2. A changed dependency is honored and the old one dropped before, during, or after a run.
3. An active change applies to every execution and evaluation until replaced or reset; a standalone run executes fresh with current arguments.
4. A reset returns a supplied input to its construction baseline, a default to its declared default, and detaches a dependency with its baseline restored, leaving the step's run state as it is.
5. An unaccepted name is refused unchanged; one occurrence changes, so siblings and shared upstream keep their inputs, and the next run or evaluation uses the new state.

**Where it fits.** Building the graph is (Compose steps whose inputs are other steps' results) `CP-094`; evaluating it is (Evaluate a dependency graph) `CP-066`; reading it is (Wait for and inspect a step's own result) `CP-068`; re-evaluation is (Re-evaluate only changed steps and dependents) `CP-092`; clearing its run state is (Reset a step's run state) `CP-101`.

**Where it strains.** A change or reset is per named input, not wholesale replacement; an unnamed input with no slot cannot be addressed by name. Object contents stay caller-owned: mutations are visible and not copied. Swapping a dependency or resetting during a run takes effect on the next execution or evaluation.
