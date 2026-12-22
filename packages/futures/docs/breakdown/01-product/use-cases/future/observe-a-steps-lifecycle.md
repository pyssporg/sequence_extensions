---
id: CP-089
type: capability
title: Observe a step's lifecycle
summary: Observe each started step execution's start and exactly one settlement without changing its body, with any failure observed before settlement and observer failure kept harmless.
date: 2026-12-18
status: current
---

# Observe a step's lifecycle

## Purpose

The engineer embedding a graph uses this capability to see each started step execution's start, settlement, and any failure out of band; without it, progress and failure visibility requires editing every step body.

---

An engineer may need progress and failure visibility without editing step bodies. Observations describe each execution out of band, including cancellation, and never control the work; per-attempt outcomes and durations belong to (Set retry and time limits on a step) `CP-090`.

**The request** is "tell me when each step starts, settles, and fails, without changing the steps."

**The goal** is ordered start, failure, and settlement observations per started execution, delivered without touching the step body.

**The observable outcome** is that an observer sees start before body entry and exactly one settlement for every started execution, including cancellation. Cancelled-before-start work emits nothing, fresh executions report again, and observer failure cannot change the run.

1. Every started execution emits start before body entry and exactly one settlement when its logical outcome settles, including cancellation; cancellation after start emits no failure observation.
2. On failure, a failure observation precedes settlement.
3. Work that never runs emits nothing, including an execution cancelled before start or work skipped because a dependency failed.
4. Every fresh execution reports its lifecycle again.
5. An observer that fails does not break the run or change the step's outcome.

**Where it fits.** Failure handling and dependent cancellation are (Compose and evaluate a dependency graph) `CP-066`; per-attempt reports are (Set retry and time limits on a step) `CP-090`; running and inspecting one step alone is (Run and inspect one step on its own) `CP-093`; re-execution after a change is (Control re-evaluation of a graph) `CP-092`.

**Where it strains.** Observations are notifications, not controls: they cannot cancel, retry, or rewrite a step, and an observer's failure never affects the run.
