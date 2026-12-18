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

A step that has run may hold a result, error, or cancellation the caller wants gone without rebuilding it. Clearing returns the step to its initial before-run state; resetting an input remains the separate act (Change or reset one input of a step) `CP-091`.

**The request** is "clear this step's stored run state and block any stale settlement."

**The goal** is one step returned to its initial before-run state with nothing left to settle it, inputs, limits, observations, other steps, and graph relationships unchanged.

**The observable outcome** is that a caller can clear one step's run state, see its result, error, and cancellation gone, have late work unable to settle it, and keep everything else unchanged.

1. Clearing leaves the step in its initial before-run state: no result, no error, no cancellation.
2. Declared inputs, argument overrides, attempt limits, and observations stay unchanged; resetting an input remains (Change or reset one input of a step) `CP-091`.
3. A standalone run still executes fresh through (Run one step on its own) `CP-093`; a later graph evaluation treats the cleared step as unrun and runs it.
4. Work still running when cleared cannot later settle the step; clearing prevents stale settlement but does not stop that work or release its capacity, and cancellation remains separate.
5. Clearing leaves other steps and graph relationships unchanged, repeated clearing of an unrun step is harmless, and inputs and graph edges are never reset.

**Where it fits.** Running it fresh is (Run one step on its own) `CP-093`; evaluating its graph is (Evaluate a dependency graph) `CP-066`; changing its inputs is (Change or reset one input of a step) `CP-091`; inspecting it afterward is (Wait for and inspect a step's own result) `CP-068`.

**Where it strains.** Clearing removes one step's stored run state only: inputs, overrides, graph edges, attempt limits, and observations stay as they were, and it is not required before a standalone run. Work already running keeps running and holds its capacity; cancellation is separate through (Wait for and inspect a step's own result) `CP-068` and (Cancel an evaluation and its pending work) `CP-097`, and its late outcome never settles the cleared step.
