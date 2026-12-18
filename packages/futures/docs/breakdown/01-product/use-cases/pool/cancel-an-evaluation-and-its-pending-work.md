---
id: CP-097
type: capability
title: Cancel an evaluation and its pending work
summary: Cancel an evaluation's pending work without disturbing other evaluations or scopes, leaving running work and a terminally closed scope.
date: 2026-12-18
status: current
---

# Cancel an evaluation and its pending work

## Purpose

The caller stopping an evaluation uses this capability to cancel its pending work without disturbing other evaluations or scopes; without it, stopping one evaluation leaves queued work to run or affects unrelated work.

---

A caller may stop an evaluation before all its work begins, for example when abandoning a superseded calculation or closing its scope. Cancelling stops the evaluation's scheduled work that has not started; running work is not preempted and finishes. Only work this evaluation scheduled is cancelled — other work and scopes continue — and a closed scope accepts no new work with later submissions cancelled, terminally; stopping one running step directly is (Wait for and inspect a step's own result) `CP-068`.

**The request** is "stop this evaluation's pending work without disturbing other evaluations or leaving unrelated work cancelled."

**The goal** is cancellation of the evaluation's pending scheduled work, with running work left in place, other evaluations and scopes untouched, and a closed scope accepting no new work.

**The observable outcome** is that a caller can stop one evaluation's pending work while running work finishes and other evaluations and scopes continue unaffected; closing the scope leaves it closed.

1. Cancelling stops work the evaluation scheduled that has not started; those pending steps never run.
2. Work already running is not preempted and finishes.
3. Only work this evaluation scheduled is cancelled; unscheduled steps, other evaluations, and other scopes keep running and keep their results.
4. Closing an evaluation scope is terminal: no new work, later submissions cancelled, and it cannot be reused.
5. Cancellation is not a verdict or record; the caller reads each step's result or cancellation and decides what it means.

**Where it fits.** Evaluating the graph is (Evaluate a dependency graph) `CP-066`; cancelling one step directly is (Wait for and inspect a step's own result) `CP-068`; cancelling work that depends on a failure is (Cancel only work that depends on a failure) `CP-076`; re-evaluating changed work is (Re-evaluate only changed steps and dependents) `CP-092`.

**Where it strains.** Cancellation stops pending work, not work already running; use a single step's cancellation to stop a running step. Closing the scope is terminal and does not rewind results already settled.
