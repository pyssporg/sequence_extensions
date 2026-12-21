---
id: CP-090
type: capability
title: Set retry and time limits on a step
summary: Declare a per-attempt time limit, retries, and delay for a step; stop isolated timed-out work, reject invalid declarations, and keep step outcomes deterministic.
date: 2026-12-18
status: current
---

# Set retry and time limits on a step

## Purpose

The engineer whose steps can hang or fail transiently uses this capability to declare how long one attempt may run and how many attempts a step gets; without it, a stuck step blocks its caller and a flaky step ends in failure.

---

A step that hangs or fails transiently should not block its caller or end in failure. The caller declares a per-attempt time limit, a retry count, and a delay between attempts where the step is built, so the same code and inputs give the same step outcome; a timed-out isolated attempt stops before the next starts.

**The request** is "run this step under a per-attempt time limit and retry policy and stop it when it outruns them."

**The goal** is the declared attempts, each bounded by the time limit and separated by the delay, with isolated timeouts stopped and each attempt's outcome and duration reported.

**The observable outcome** is that a caller can execute a flaky or hanging step under its declared limits without intervention, see each attempt's outcome and duration, and have an invalid declaration refused before work starts.

1. A transiently failing step succeeds on a retry using the declared attempt count and delay without caller intervention.
2. A step exceeding its per-attempt time limit reports a timeout on each attempt and fails after the declared attempts.
3. An isolated timed-out attempt is stopped before the next starts; a non-isolated timed-out attempt reports timeout while its work may continue.
4. Cancelling a step ends its between-attempt wait, and an invalid declaration is rejected before any work starts.
5. Each attempt reports its outcome and duration, and the same code and inputs give the same step outcome.

**Where it fits.** Running and inspecting it alone is (Run and inspect one step on its own) `CP-093`; evaluating its graph is (Compose and evaluate a dependency graph) `CP-066`; lifecycle observations are (Observe a step's lifecycle) `CP-089`.

**Where it strains.** A time limit bounds one attempt, not the whole step across retries. Without isolation, timed-out work may keep running until it finishes. The library keeps no audit trail or history: attempt reports belong to the caller.
