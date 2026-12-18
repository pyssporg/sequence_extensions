---
id: CP-101
type: capability
title: Reset a step's run state
summary: Reset one step's run state to its initial before-run state, clearing its result, error, or cancellation while keeping its inputs, limits, and observations.
date: 2026-12-18
status: current
---

# Reset a step's run state

## Purpose

The caller discarding one step's stored outcome uses this capability to return its run state to its initial before-run state without rebuilding the step; without it, a finished, failed, or cancelled outcome cannot be cleared cleanly.

---

A step that has run may hold a result, an error, or a cancellation, and the caller may want that stored outcome gone without rebuilding the step. Clearing run state returns one step to its initial before-run state: no result, no error, no cancellation. Its declared inputs, argument overrides, attempt limits, and observations stay unchanged; resetting an input is a separate act through (Change or reset one input of a step) `CP-091`. Clearing one step leaves other steps and graph relationships unchanged, clearing an unrun step is harmless, and clearing never resets inputs or graph edges. Work still running when the state is cleared cannot later settle that step with its result or failure; clearing removes the stored outcome and prevents stale settlement, but it does not stop that work or release its capacity, and cancellation is separate. Clearing is not what lets a standalone run execute: every call to (Run one step on its own) `CP-093` executes fresh anyway, while a graph evaluation treats the cleared step as unrun.

**The request** is "clear this step's stored run state and block any stale settlement."

**The goal** is one step returned to its initial before-run state, with no result, error, or cancellation and nothing left to settle it, while its inputs, overrides, attempt limits, observations, other steps, and graph relationships stay unchanged.

**The observable outcome** is that a caller can clear one step's run state, see its result, error, and cancellation gone and the step ready to run, have late work from before the clear be unable to settle it, and keep inputs, limits, observations, other steps, and graph relationships unchanged.

1. Clearing a step's run state leaves that step in its initial before-run state: no result, no error, no cancellation.
2. Declared inputs, argument overrides, attempt limits, and observations remain unchanged; resetting an input remains the separate capability (Change or reset one input of a step) `CP-091`.
3. A standalone run still executes the step fresh through (Run one step on its own) `CP-093`, and a later graph evaluation treats the cleared step as unrun and executes it.
4. Work still running when the state is cleared cannot later settle that step with its result or failure; clearing removes the stored outcome and prevents stale settlement, does not stop that work or release its capacity, and cancellation remains separate.
5. Clearing one step leaves other steps and graph relationships unchanged, repeated clearing of an unrun step is harmless, and clearing run state does not reset inputs or graph edges.

**Where it fits.** Running a step fresh is (Run one step on its own) `CP-093`; evaluating its graph is (Evaluate a dependency graph) `CP-066`; changing or resetting its inputs is (Change or reset one input of a step) `CP-091`; inspecting the step afterward is (Wait for and inspect a step's own result) `CP-068`; re-evaluation after an input change is (Re-evaluate only changed steps and dependents) `CP-092`.

**Where it strains.** Clearing removes one step's stored run state only: inputs, overrides, graph edges, attempt limits, and observations stay as they were. It is not required before a standalone run, which always executes fresh. Work already running keeps running and holds its capacity; cancellation is the separate act that stops it through (Wait for and inspect a step's own result) `CP-068` and (Cancel an evaluation and its pending work) `CP-097`. Its late outcome never settles the cleared step.
