---
id: CP-089
type: capability
title: Observe a step's lifecycle
summary: Learn when each step starts, ends, and fails, without wrapping or editing the steps
date: 2026-12-17
status: current
---

# Observe a step's lifecycle

## Purpose

The engineer embedding a graph uses this capability to observe each step's start, end, and failure out of band; without it, progress and failure visibility require editing every step body.

---

Embedding tools want per-step signals — a heartbeat for long steps, a metric per step, a marker on failure — but steps are ordinary functions owned by the campaign, not hooks the library provides. The signals must be delivered once per step, on any outcome, without the step knowing, and a broken observer must not hurt the run.

**The request** is "tell me when each step starts and ends, and when it fails, without changing the steps."

**The goal** is one start observation per step execution, one end observation when it settles, an error observation immediately before the end one on failure, and delivery independent of the step body.

**The observable outcome** is that a step's callbacks fire once per execution, in order start, (error), end; a step cancelled before it starts reports nothing; a step cancelled after it started reports its end without an error; a callback that raises is swallowed and does not change the step's outcome.

1. On a step that runs, the callbacks fire once, in the order start, error (only on failure), end.
2. On a failure, the error observation carries the failure and fires immediately before the end observation.
3. A step whose dependency failed is never started and reports no observations; a step cancelled after it started reports its end without an error.
4. A callback that raises does not break the run or affect the step's outcome.

**The evidence** is `packages/futures/tests/test_lifecycle.py:13` (`test_lifecycle_callbacks_fire_once_in_order_on_success`), `:25` (`test_lifecycle_callbacks_fire_error_then_end_on_exception`), `:43` (`test_lifecycle_callbacks_swallow_hook_exceptions`), `:51` (`test_lifecycle_callbacks_do_not_fire_for_pending_cancelled_node`), and `:58` (`test_lifecycle_callbacks_fire_on_end_without_error_when_cancelled_after_start`).

**Where it fits.** What the failure observation means is (Decide what a failure does) `CP-076`; per-attempt reporting (one record per attempt, including retries) is a separate, opt-in signal on the attempt bound declared in (Declare a step's attempt bound) `CP-090`.

**Where it strains.** Observations are notifications, not controls: they cannot cancel, retry, or rewrite a step; delivery is synchronous in the thread that settles the step, and the run does not wait for a callback; a swallowed callback exception is silent — a failing observer is the observer's problem, not the run's.
