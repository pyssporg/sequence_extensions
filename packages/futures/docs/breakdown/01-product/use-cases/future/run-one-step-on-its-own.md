---
id: CP-093
type: capability
title: Run one step on its own
summary: Run one step directly without evaluating its graph, using only inputs already available and reusing the settled result on an unchanged rerun.
date: 2026-12-18
status: current
---

# Run one step on its own

## Purpose

The caller running a single step without an evaluation uses this capability to execute it directly and read its result; without it, every standalone check needs a full graph evaluation.

---

A caller may want to execute one step by itself, to check the step, rehearse an input change, or use it outside a graph evaluation. Running it on its own executes that step directly without scheduling or evaluating the graph it belongs to. Every declared input must already be available: a plain value is used as given, and a future input that already has a result supplies that result. Running alone does not evaluate or start dependencies that are not ready; an unavailable input, including a future without a result yet, may be reported as an error and the step can be left unrun. The step's own result is returned exactly as produced through (Return exactly what the step produced) `CP-095`; the run neither resolves nor schedules a pending result it returns. A second run of an unchanged step returns the settled result without executing the body again; a change or reset makes the next run execute the step again.

**The request** is "run this one step by itself and give me its result."

**The goal** is one direct execution of a step under its available declared inputs and attempt limits, a settled result on an unchanged rerun, and no graph evaluation.

**The observable outcome** is that a caller can execute one step by itself from inputs already available, read its result exactly as produced, report an unavailable future input as an error without running the step, rerun only after a change, and start no graph evaluation.

1. Running one step on its own executes it directly without creating an evaluation or scheduling its graph.
2. An available input is used as given: a plain value directly, or the result of a future input that has already settled.
3. An unavailable input, including a future with no result yet, may be reported as an error; the step does not run and no dependency is evaluated or started for it.
4. A second run of an unchanged step returns its settled result without running the body again; a change or reset makes the next standalone run execute the step, returning its own result exactly as produced with no implicit resolution or scheduling of a returned pending result.
5. Declared attempt limits and lifecycle observations apply to the standalone run, and a failure or cancellation reports on that step's own result.

**Where it fits.** Composing the step is (Compose steps whose inputs are other steps' results) `CP-094`; exact result return is (Return exactly what the step produced) `CP-095`; reading or cancelling it is (Wait for and inspect a step's own result) `CP-068`; attempt limits are (Set retry and time limits on a step) `CP-090`; evaluation is (Evaluate a dependency graph) `CP-066`.

**Where it strains.** Running alone evaluates no graph: dependencies are not started, shared work is not reused across steps, and the caller owns reading a returned pending result. An input whose future has not settled is not awaited or resolved into a value; it may be reported as unavailable instead. Running alone gives no concurrency bound, no dependency-driven scheduling, and no evaluation cancellation; use a graph evaluation for those. A step that returns pending work needs a graph evaluation before that work's final value can be observed.
