---
id: CP-093
type: capability
title: Run one step on its own
summary: Run one step directly from available inputs, fresh on every call, returning its exact result without evaluating its graph.
date: 2026-12-18
status: current
---

# Run one step on its own

## Purpose

The caller executing one step without a graph evaluation uses this capability to run it directly and read its exact result; without it, every standalone check needs a full evaluation.

---

A caller may run one step alone to check it, rehearse an input change, or use it outside a graph. Running alone never starts or evaluates dependencies; declared inputs must already be available as a plain value or a settled value outcome, and an input future that is pending, failed, or cancelled is unavailable and reports an error with the step unrun.

**The request** is "run this one step by itself and give me exactly what it produced."

**The goal** is one fresh direct execution from available inputs, returning the step's raw result exactly as produced with no graph evaluation.

**The observable outcome** is that a caller can run one step alone, receive its exact result including any returned pending work, get an unavailable-input error for a pending, failed, or cancelled input future without the step body running, and reuse the current result by reading instead of rerunning.

1. Running alone executes the step directly and never evaluates its dependencies or starts a graph evaluation.
2. Every call executes fresh, regardless of a prior result, error, or cancellation.
3. Declared inputs are used as given: a plain value or settled value outcome is used directly; a future input that is pending, failed, or cancelled is unavailable and reports an error with the step body unrun.
4. The step returns exactly what it produced, including returned pending work, with no implicit resolution or scheduling; reuse is the caller's choice to read the current result through (Wait for and inspect a step's own result) `CP-068` instead of rerunning.
5. Attempt limits, lifecycle observation, and failure or cancellation reporting apply to the run through (Set retry and time limits on a step) `CP-090`, (Observe a step's lifecycle) `CP-089`, and (Wait for and inspect a step's own result) `CP-068`.

**Where it fits.** Passing a future as an input is (Pass a future as an input to a step) `CP-094`; reading or cancelling it is (Wait for and inspect a step's own result) `CP-068`; clearing its stored state is (Reset a step's run state) `CP-101`; evaluating a graph is (Evaluate a dependency graph) `CP-066`.

**Where it strains.** Running alone never evaluates a graph, reuses shared work, or resolves returned pending work; a caller wanting a returned pending result's final value needs a graph evaluation. A future input that is not a settled value is unavailable and not awaited, and running alone gives no concurrency bound or evaluation cancellation.
