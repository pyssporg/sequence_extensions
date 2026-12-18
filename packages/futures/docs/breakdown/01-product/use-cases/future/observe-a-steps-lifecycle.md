---
id: CP-089
type: capability
title: Observe a step's lifecycle
summary: Observe each step execution's start, settlement, and failure without editing step bodies, and keep an observer failure from changing the run.
date: 2026-12-18
status: current
---

# Observe a step's lifecycle

## Purpose

The engineer embedding a graph uses this capability to observe each step's start, settlement, and failure out of band; without it, progress and failure visibility requires editing every step body.

---

Embedding tools want per-step signals, such as a heartbeat for long steps, a metric per step, or a failure marker, but step bodies belong to the caller. Observations report one step execution: when it starts and when it settles, carrying the failure when the step fails. A step cancelled after it starts still reports start and settlement, with no failure; a step cancelled before it starts or because a dependency failed reports nothing. Every fresh execution, including another standalone run, reports observations again. Per-attempt outcomes and durations belong to (Set retry and time limits on a step) `CP-090`. A broken observer must not hurt the run.

**The request** is "tell me when each step starts, settles, and fails, without changing the steps."

**The goal** is a start and settlement observation per step execution, and a failure observation before settlement on failure, delivered without touching the step body.

**The observable outcome** is that an observer sees each executed step start, settle, and fail without touching the step body, hears nothing for work that never ran, hears again on re-execution, and cannot change the run if it fails.

1. A step that runs reports start before its body and settlement after it settles, once in that order.
2. On failure, the failure observation carries the failure before settlement.
3. A step cancelled before it starts, or because a dependency failed, reports nothing.
4. A step cancelled after it starts reports start then settlement, with no failure.
5. Every fresh execution, including another standalone run or re-execution after a change, reports start and settlement again; observations need no wrapping of the body, and an observer that raises does not break the run or change the step's outcome.

**Where it fits.** What a failure observation means is (Cancel only work that depends on a failure) `CP-076`; per-attempt reports are (Set retry and time limits on a step) `CP-090`; running one step alone is (Run one step on its own) `CP-093`; re-execution after a change is (Re-evaluate only changed steps and dependents) `CP-092`.

**Where it strains.** Observations are notifications, not controls: they cannot cancel, retry, or rewrite a step. A slow observer delays the remaining observations for that step. An observer's failure does not affect the run.
