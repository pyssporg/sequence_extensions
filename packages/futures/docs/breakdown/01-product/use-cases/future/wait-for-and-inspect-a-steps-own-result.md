---
id: CP-068
type: capability
title: Wait for and inspect a step's own result
summary: Bound and inspect one step's own result, distinguish failure, cancellation, and running work, reuse it without rerunning, and cancel it.
date: 2026-12-18
status: current
---

# Wait for and inspect a step's own result

## Purpose

The caller waiting on a long step uses this capability to bound the wait, tell its own outcome apart, and cancel that one step; without it, a wait can hang or a failure looks like a missing value.

---

A caller may need a step's result now, wait only briefly, know why no value appeared, or cancel that step. A read reports the step's own result — a finished value, a failure, a cancellation, or still running — and a returned pending result as itself; resolving it belongs to (Resolve returned work to its final value) `CP-067`. A bounded wait keeps the work and a later read reports without rerunning; (Run one step on its own) `CP-093` executes the body again.

**The request** is "tell me whether this step is finished, failed, cancelled, or still running, give me its own result, and let me stop waiting or cancel it."

**The goal** is a bounded wait or cancellation of one step that keeps its value, timeout, failure, and cancellation distinct and leaves independent work unaffected.

**The observable outcome** is that a caller can bound one wait, read the step's own outcome, read it again later without rerunning, and cancel that one step without affecting upstream or independent work.

1. A completed step returns its own value, including through a long-enough bound; a returned pending result is reported as itself.
2. A wait exceeding its bound times out without stopping the step; a later read still returns the result.
3. A failed step reports failure on read and exposes no successful value.
4. A cancelled step reports cancellation: cancelling before start prevents running, during a run ends cancelled and discards late outcomes, and a finished step keeps its result.
5. Reading a settled step reports the same outcome without rerunning; a read never resolves returned work, and cancelling one step leaves upstream and independent steps untouched.

**Where it fits.** Producing the step is (Run one step on its own) `CP-093`; exact step results are (Return exactly what the step produced) `CP-095`; resolving returned work is (Resolve returned work to its final value) `CP-067`; cancelling a whole evaluation is (Cancel an evaluation and its pending work) `CP-097`.

**Where it strains.** A timeout bounds the wait, not the work; the step keeps running until it finishes or its evaluation is cleaned up. Inspection does not retry or record anything, and reading does not start a step that no run requested. Cancelling one step leaves upstream results intact; its dependents report cancellation, not an upstream failure.
