---
id: CP-068
type: capability
title: Wait for and inspect a step's own result
summary: Bound the wait on one step, tell its own value from failure, cancellation, and running work, read the outcome later without rerunning, and cancel that step.
date: 2026-12-18
status: current
---

# Wait for and inspect a step's own result

## Purpose

The caller waiting on a long step uses this capability to bound the wait, tell its own outcome apart, and cancel that one step; without it, a wait can hang or a failure looks like a missing value.

---

A caller may need a step's result now, may wait only a short time, may need to know why the step produced no value, and may need to cancel that one step. A read reports the step's own result: a finished value, a failure, a cancellation, or work still running. When the step returned pending work, that pending result is the step's own result; resolving it belongs to (Resolve returned work to its final value) `CP-067`. A bounded wait does not discard the work, and a later read reports the outcome without running the step again. Reading a stored outcome is how a caller reuses it; executing the body again is (Run one step on its own) `CP-093`.

**The request** is "tell me whether this step is finished, failed, cancelled, or still running, give me its own result, and let me stop waiting or cancel it."

**The goal** is a bounded wait or direct cancellation of one step that keeps value, timeout, failure, and cancellation distinct, leaves the step readable afterward, and leaves independent work unaffected.

**The observable outcome** is that a caller can bound one wait, read the step's own outcome, read it again later without rerunning it, and cancel that one step without affecting upstream or independent work.

1. A completed step returns its own value, including through a wait bound long enough to cover it; a step that returned a pending result reports that pending result.
2. A wait that exceeds its bound reports a timeout without stopping the step; a later read still returns the result.
3. A failed step reports the failure on read and exposes no successful value.
4. A cancelled step reports cancellation on read; cancelling before it starts prevents it from running, cancelling while it runs ends it cancelled and discards any late outcome, and a finished step keeps its result.
5. Reading a settled step reports the same outcome without running it again; a read never resolves returned work, and cancelling one step leaves upstream and independent steps untouched.

**Where it fits.** Producing the step is (Run one step on its own) `CP-093` or (Evaluate a dependency graph) `CP-066`; exact step results are (Return exactly what the step produced) `CP-095`; resolution of returned work is (Resolve returned work to its final value) `CP-067`; what a failure does to dependents is (Cancel only work that depends on a failure) `CP-076`; cancelling a whole evaluation is (Cancel an evaluation and its pending work) `CP-097`.

**Where it strains.** A timeout bounds the wait, not the work; the step keeps running until it finishes or its evaluation is cleaned up. Inspection does not retry or record anything. Reading a step does not start one that no evaluation or standalone run requested. Cancelling one step does not undo an upstream result; dependents of the cancelled step report cancellation rather than an upstream failure.
