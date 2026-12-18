---
id: CP-093
type: capability
title: Run one step on its own
summary: Run one step directly from available inputs, executing it fresh on every call without evaluating its graph.
date: 2026-12-18
status: current
---

# Run one step on its own

## Purpose

The caller running one step without an evaluation uses this capability to execute it directly and read its result; without it, every standalone check needs a full graph evaluation.

---

A caller may execute one step alone to check it, rehearse an input change, or use it outside a graph evaluation. Declared inputs must already be available, or an unavailable input may error with the step unrun; running alone starts no dependency and returns the step's own result exactly as produced through (Return exactly what the step produced) `CP-095`. Clearing run state through (Reset a step's run state) `CP-101` discards that outcome and blocks stale late settlement but neither enables nor prevents the next run.

**The request** is "run this one step by itself and give me its result."

**The goal** is one fresh direct execution per call from available inputs under the step's attempt limits, with no graph evaluation.

**The observable outcome** is that a caller can run one step alone, read its exact result, get an error for an unavailable future without running it, and reuse by reading the current result instead of rerunning.

1. Running alone executes the step directly without creating an evaluation or scheduling its graph.
2. An available input is used as given: a plain value, or a settled future's result.
3. An unavailable or unsettled future input may error; the step does not run and no dependency starts.
4. Every call runs fresh regardless of a prior result, error, or cancellation; reuse is the explicit read through (Wait for and inspect a step's own result) `CP-068`, not another run.
5. Each run is fresh: an older run's late completion cannot settle it, attempt limits and lifecycle and attempt observations apply, the result is exact with no resolution or scheduling of returned pending work, and failure or cancellation reports on the step's own result.

**Where it fits.** Composing it is (Compose steps whose inputs are other steps' results) `CP-094`; exact result return is (Return exactly what the step produced) `CP-095`; reading or cancelling it is (Wait for and inspect a step's own result) `CP-068`; clearing its outcome is (Reset a step's run state) `CP-101`.

**Where it strains.** Running alone evaluates no graph: dependencies are not started, shared work is not reused, and the caller owns reading a returned pending result, which needs a graph evaluation for its final value. An unsettled future input is not awaited; running alone gives no concurrency bound, dependency scheduling, or evaluation cancellation — use (Evaluate a dependency graph) `CP-066` for those.
