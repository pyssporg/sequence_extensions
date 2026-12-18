---
id: CP-068
type: capability
title: Wait for and inspect a step's own result
summary: Wait a bounded time for one step, distinguish its outcome from running, failure, or cancellation, and cancel that step.
date: 2026-12-18
status: current
---

# Wait for and inspect a step's own result

## Purpose

The caller waiting on a step uses this capability to bound the wait, tell its outcome apart from running work, and cancel that step; without it, a wait can hang or a failure looks like a missing value.

---

A caller may need a step's result now, wait only briefly, know why no value appeared, or cancel that step. A read reports the step's own outcome — a value, a failure, a cancellation, or still running — and never reruns it; a returned pending result is reported as itself, and resolving it belongs to (Evaluate a dependency graph) `CP-066`.

**The request** is "tell me whether this step is finished, failed, cancelled, or still running, give me its own result, and let me stop waiting or cancel it."

**The goal** is a bounded wait or cancellation of one step that keeps its value, running state, failure, and cancellation distinct and leaves other work unaffected.

**The observable outcome** is that a caller can bound one wait, distinguish the step's outcome from running work, read it again without rerunning, and cancel that one step without disturbing other work.

1. A completed step reports its own value, including a returned pending result as itself, and reading again reports the same outcome without rerunning.
2. A wait that exceeds its bound times out without stopping the step.
3. A failed step reports failure and exposes no successful value; a cancelled step reports cancellation.
4. Cancelling one step before it starts prevents it running; during a run it ends cancelled; a finished step keeps its result.
5. Cancelling one step leaves upstream and independent work untouched, and cancelling a whole evaluation is (Cancel an evaluation and its pending work) `CP-097`.

**Where it fits.** Producing the step and attempting it again is (Run one step on its own) `CP-093`; resolving returned pending work is (Evaluate a dependency graph) `CP-066`; cancelling a whole evaluation is (Cancel an evaluation and its pending work) `CP-097`.

**Where it strains.** A timeout bounds the wait, not the work; the step keeps running until it finishes or its evaluation is cleaned up. Reading never starts a step that no run requested and never resolves returned pending work.
