---
id: CP-090
type: capability
title: Set retry and time limits on a step
summary: Bound each attempt with a time limit, retries, and delay, report attempt outcomes and durations, stop isolated timeouts, and reject invalid declarations.
date: 2026-12-18
status: current
---

# Set retry and time limits on a step

## Purpose

The engineer whose steps can hang or fail transiently uses this capability to declare how long one attempt may run and how many attempts a step gets; without it, a stuck step blocks the run and a flaky step fails the whole run.

---

A step that never returns cannot be hurried, and a step that fails once should not end a campaign. The same code and inputs must give the same verdict, so the attempt policy — time limit, retries, and between-attempt wait — is declared where the step is built. A timed-out attempt reports timeout even when its work cannot be interrupted; an isolated timed-out attempt stops before the next starts.

**The request** is "run this step with a time limit and retries, and stop it if it outruns them."

**The goal** is exactly the declared attempts, each bounded, with the between-attempt wait ending on cancellation, a timed-out isolated attempt stopped, and each attempt's outcome and duration reported.

**The observable outcome** is that a caller can run a flaky or hanging step under its declared attempt policy without intervention, read each attempt's outcome and duration, and see an invalid declaration refused before work starts.

1. A transiently failing step succeeds on a retry without caller intervention, using the declared attempt count and delay.
2. A step exceeding its per-attempt time limit reports a timeout on each attempt and fails after the declared attempts.
3. Attempts wait between tries, and the wait ends if the step is cancelled.
4. An isolated timed-out attempt is stopped before the next starts, even when its work cannot be interrupted; a non-isolated attempt reports timeout while its work may continue.
5. An invalid attempt declaration is rejected before any work starts, each attempt reports its outcome and duration, and the same code and inputs give the same verdict.

**Where it fits.** Running it alone is (Run one step on its own) `CP-093`; evaluating its graph is (Evaluate a dependency graph) `CP-066`; waiting within a read is (Wait for and inspect a step's own result) `CP-068`; lifecycle observations are (Observe a step's lifecycle) `CP-089`; the verdict stays with the caller.

**Where it strains.** A time limit bounds an attempt, not the whole step across retries. Without isolated attempts, timed-out work may keep running until it finishes; only isolated attempts stop mid-work. The library keeps no run record: attempt reports belong to the caller.
