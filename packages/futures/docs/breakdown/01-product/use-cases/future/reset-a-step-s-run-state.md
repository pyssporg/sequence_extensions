---
id: CP-101
type: capability
title: Reset a step's run state
summary: Clear one step's stored run state back to before-run while keeping inputs, limits, observations, and relationships unchanged.
date: 2026-12-18
status: current
---

# Reset a step's run state

## Purpose

The caller discarding one step's stored outcome uses this capability to return its run state to before-run without rebuilding the step; without it, a finished, failed, or cancelled outcome cannot be cleared cleanly.

---

A step that has run may hold a result, error, or cancellation the caller wants gone without rebuilding it. Clearing returns that step alone to its before-run state; overwriting an input remains the separate act (Overwrite one input of a step) `CP-091`.

**The request** is "clear this step's stored run state and block any stale settlement."

**The goal** is one step back at its before-run state, with nothing late able to settle it and everything else unchanged.

**The observable outcome** is that a caller can clear one step's stored result, error, cancellation, and any recorded failure origin, have late work unable to settle it, and keep inputs, limits, observations, other steps, and graph relationships unchanged.

1. Clearing removes the step's stored result, error, cancellation, and any recorded failure origin, returning it to before-run.
2. Declared inputs, argument overrides, attempt limits, and observations stay unchanged.
3. Work still running when cleared cannot later settle the step; clearing does not stop that work or release its capacity.
4. Clearing leaves other steps and graph relationships unchanged, and repeating it on an already-cleared step is harmless.
5. Clearing is not needed to make the step run: a standalone run still executes fresh through (Run one step on its own) `CP-093`, and a later evaluation treats the step as unrun.

**Where it fits.** Running it fresh is (Run one step on its own) `CP-093`; evaluating its graph is (Evaluate a dependency graph) `CP-066`; forcing the whole chain is (Force a re-run of the full chain) `CP-104`; overwriting its input is (Overwrite one input of a step) `CP-091`; inspecting it afterward is (Wait for and inspect a step's own result) `CP-068`.

**Where it strains.** Clearing covers one step's stored run state only; it never stops running work, releases capacity, or resets inputs or graph edges. Cancellation stays separate through (Wait for and inspect a step's own result) `CP-068` and (Cancel an evaluation and its pending work) `CP-097`.
