---
id: CP-089
type: capability
title: Observe a step's lifecycle
summary: Learn when each step starts, settles, and fails out of band, without wrapping or editing step bodies, and keep an observer failure from changing the run
date: 2026-12-17
status: current
---

# Observe a step's lifecycle

## Purpose

The engineer embedding a graph uses this capability to observe each step's start, settlement, and failure out of band; without it, progress and failure visibility require editing every step body.

---

Embedding tools want per-step signals — a heartbeat for long steps, a metric per step, a marker on failure — but steps are ordinary functions owned by the caller, not hooks the library provides. Observations report one step execution: when it starts and when it settles, with the failure carried when the step fails. A step cancelled after it starts still reports a start and a settlement, with no failure; a step cancelled before it starts or because a dependency failed reports nothing. A step that executes again reports observations again for that execution. Per-attempt outcomes and durations are a separate report owned by (Set retry and time limits on a step) `CP-090`. A broken observer must not hurt the run.

**The request** is "tell me when each step starts and settles, and when it fails, without changing the steps."

**The goal** is one start observation per step execution, one settlement observation when it settles, a failure observation before settlement on failure, and delivery independent of the step body.

**The observable outcome** is that a step that runs reports start and settlement once in order, a failure observation carries the failure before settlement, a step cancelled before it starts or cancelled because a dependency failed reports nothing, a step cancelled after it starts reports start then settlement with no failure observation, re-execution reports lifecycle again per execution, and an observer that raises does not change the step's outcome.

1. A step that runs reports start before its body and settlement after it settles, once in that order.
2. On failure, the failure observation carries the failure before the settlement observation.
3. A step cancelled before it starts, or cancelled because a dependency failed, reports no observations.
4. A step cancelled after it starts reports start then settlement, with no failure observation.
5. A step that executes again reports start and settlement again for that execution; observations need no editing or wrapping of the step body, and an observer that raises does not break the run or change the step's outcome.

**Where it fits.** What a failure observation means is (Decide what a failure does) `CP-076`; per-attempt outcome and duration reports are (Set retry and time limits on a step) `CP-090`; a step that runs again after a change is (Re-evaluate only the changed step and its dependents) `CP-092`.

**Where it strains.** Observations are notifications, not controls: they cannot cancel, retry, or rewrite a step. A slow observer delays delivery of the remaining observations for that step, and an observer's failure has no effect on the run — a failing observer is the observer's problem, not the run's.
