---
id: CP-093
type: capability
title: Run one step on its own
summary: Run one step directly without evaluating its graph, using only inputs already available and executing the step fresh on every run.
date: 2026-12-18
status: current
---

# Run one step on its own

## Purpose

The caller running a single step without an evaluation uses this capability to execute it directly and read its result; without it, every standalone check needs a full graph evaluation.

---

A caller may want to execute one step by itself, to check it, rehearse an input change, or use it outside a graph evaluation. Running it alone executes that step directly without scheduling or evaluating its graph. Every declared input must already be available: a plain value is used as given, and a future input with a result supplies that result. Running alone does not evaluate or start unready dependencies; an unavailable input, including a future with no result yet, may be reported as an error and the step left unrun. The step's own result is returned exactly as produced through (Return exactly what the step produced) `CP-095`; the run neither resolves nor schedules a returned pending result. Every call executes the body fresh, even with a stored result, error, or cancellation; no prior outcome is reused implicitly. To reuse the current result, the caller reads it through (Wait for and inspect a step's own result) `CP-068` instead of running again. Clearing stored run state through (Reset a step's run state) `CP-101` discards that outcome and blocks stale late settlement; it neither enables nor prevents the next run.

**The request** is "run this one step by itself and give me its result."

**The goal** is one fresh direct execution per call under available declared inputs and attempt limits, its exact result returned, and no graph evaluation.

**The observable outcome** is that a caller can execute one step alone from available inputs, read its exact result on every run, report an unavailable future input as an error without running the step, choose reuse by reading the current result instead of rerunning, and start no graph evaluation.

1. Running one step on its own executes it directly without creating an evaluation or scheduling its graph.
2. An available input is used as given: a plain value directly, or the already-settled result of a future input.
3. An unavailable input, including a future with no result yet, may be reported as an error; the step does not run and no dependency is evaluated or started for it.
4. Every call executes the body fresh regardless of a previous result, error, or cancellation; reuse is the caller's explicit read of the current result through (Wait for and inspect a step's own result) `CP-068`, not another run.
5. Each run starts a fresh evaluation state: a stale completion from an older run cannot settle it, declared attempt limits and lifecycle and attempt observations apply to the new execution, and the result is returned exactly as produced with no implicit resolution or scheduling of a returned pending result; failure or cancellation reports on the step's own result.

**Where it fits.** Composing the step is (Compose steps whose inputs are other steps' results) `CP-094`; exact result return is (Return exactly what the step produced) `CP-095`; reading or cancelling the current outcome is (Wait for and inspect a step's own result) `CP-068`; attempt limits are (Set retry and time limits on a step) `CP-090`; evaluation is (Evaluate a dependency graph) `CP-066`; clearing a stored outcome while keeping inputs is (Reset a step's run state) `CP-101`.

**Where it strains.** Running alone evaluates no graph: dependencies are not started, shared work is not reused across steps, and the caller owns reading a returned pending result. An unsettled future input is not awaited or resolved; it may be reported as unavailable. Running alone gives no concurrency bound, no dependency-driven scheduling, and no evaluation cancellation; use a graph evaluation for those. A returned pending result needs a graph evaluation before its final value can be observed.
