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

Embedding tools want per-step signals — a heartbeat for long steps, a metric per step, a marker on failure — but steps are ordinary functions owned by the caller, not hooks the library provides. Observations report one step execution: a start when the body is about to run, then a settlement, with a failure observation immediately before settlement on failure. Per-attempt outcomes and durations are a separate report owned by (Declare a step's attempt bound) `CP-090`. A broken observer must not hurt the run.

**The request** is "tell me when each step starts and settles, and when it fails, without changing the steps."

**The goal** is one start observation per step execution, one settlement observation when it settles, a failure observation immediately before settlement on failure, and delivery independent of the step body.

**The observable outcome** is that a step that runs reports start and settlement once in order, a failure observation carries the failure immediately before settlement, a step cancelled before it starts reports nothing, and an observer that raises is ignored and does not change the step's outcome.

1. A step that runs reports start before its body and settlement after it settles, once in that order.
2. On failure, the failure observation carries the failure and fires immediately before the settlement observation.
3. A step cancelled before it starts reports no observations; a step cancelled after it starts is outside this promise, so this leaf makes no claim about that case.
4. Observations are delivered per step execution without editing or wrapping the step body.
5. An observer that raises does not break the run or change the step's outcome.

**Where it fits.** What a failure observation means is (Decide what a failure does) `CP-076`; per-attempt outcome and duration reports are (Declare a step's attempt bound) `CP-090`; a step that runs again after a change is (Re-evaluate only the changed step and its dependents) `CP-092`.

**Where it strains.** Observations are notifications, not controls: they cannot cancel, retry, or rewrite a step. Delivery does not make the run wait for an observer, and an observer's failure is swallowed silently — a failing observer is the observer's problem, not the run's. Post-start cancellation and re-observation after re-execution are not yet promised.
