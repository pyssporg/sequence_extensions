---
id: CP-089
type: capability
title: Observe a step's lifecycle
summary: Observe each executed step's start, settlement, and failure without changing its body, and keep observer failure harmless.
date: 2026-12-18
status: current
---

# Observe a step's lifecycle

## Purpose

The engineer embedding a graph uses this capability to see each step's start, settlement, and failure out of band; without it, progress and failure visibility requires editing every step body.

---

An observer can report one step execution's start and settlement, with a failure report on failure, without editing the step body. Work that never runs reports nothing, and every fresh execution reports again; per-attempt outcomes and durations belong to (Set retry and time limits on a step) `CP-090`.

**The request** is "tell me when each step starts, settles, and fails, without changing the steps."

**The goal** is start, failure, and settlement observations per executed step, delivered without touching the step body.

**The observable outcome** is that an observer sees each executed step start, settle, and fail without touching its body, hears nothing for work that never ran, and cannot change the run if it fails.

1. A step that runs reports start before its body and settlement after it settles.
2. On failure, a failure observation precedes settlement.
3. A step that never runs — cancelled before start or because a dependency failed — reports nothing; a step cancelled after start reports start then settlement with no failure.
4. Every fresh execution reports again.
5. An observer that fails does not break the run or change the step's outcome.

**Where it fits.** Failure handling and dependent cancellation are (Compose and evaluate a dependency graph) `CP-066`; per-attempt reports are (Set retry and time limits on a step) `CP-090`; running and inspecting one step alone is (Run and inspect one step on its own) `CP-093`; re-execution after a change is (Control re-evaluation of a graph) `CP-092`.

**Where it strains.** Observations are notifications, not controls: they cannot cancel, retry, or rewrite a step, and an observer's failure never affects the run.
