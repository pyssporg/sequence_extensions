---
id: CP-097
type: capability
title: Cancel an evaluation and its pending work
summary: Cancel an evaluation's pending work without disturbing other evaluations or scopes, leaving running work in place and a closed scope accepting no new work.
date: 2026-12-18
status: current
---

# Cancel an evaluation and its pending work

## Purpose

The caller stopping an evaluation uses this capability to cancel its pending work without disturbing other evaluations or scopes; without it, stopping one evaluation leaves queued work to run or affects unrelated work.

---

A caller may need to stop an evaluation before all its work begins, for example when abandoning a superseded calculation or closing its evaluation scope. Cancelling the evaluation cancels work it scheduled that has not started, so pending steps never run. Work already running is not preempted; it finishes. Only work this evaluation scheduled is cancelled: steps it never scheduled, work from other evaluations, and work in other evaluation scopes continue unchanged. A closed evaluation scope accepts no new work and leaves later submissions cancelled; closing is terminal. Stopping one running step directly is (Wait for and inspect a step's own result) `CP-068`.

**The request** is "stop this evaluation's pending work without disturbing other evaluations or leaving unrelated work cancelled."

**The goal** is cancellation of the evaluation's pending scheduled work, with running work left in place, other evaluations and scopes untouched, and a closed scope accepting no new work.

**The observable outcome** is that a caller can stop one evaluation's pending work while running work finishes and other evaluations and scopes continue unaffected; closing the scope leaves it closed to new work.

1. Cancelling an evaluation cancels work it scheduled that has not started; those pending steps never run.
2. Work already running is not preempted and finishes.
3. Only work this evaluation scheduled is cancelled; unscheduled steps, other evaluations, and other evaluation scopes keep running and keep their results.
4. Closing an evaluation scope is terminal: it accepts no new work, leaves later submissions cancelled, and cannot be reused.
5. Cancellation is not a verdict or a record; the caller reads each step's own result or cancellation and decides what it means.

**Where it fits.** Evaluating the graph is (Evaluate a dependency graph) `CP-066`; cancelling one step directly is (Wait for and inspect a step's own result) `CP-068`; cancelling work that depends on a failure is (Cancel only work that depends on a failure) `CP-076`; re-evaluating changed work is (Re-evaluate only changed steps and dependents) `CP-092`; resolving returned work is (Resolve returned work to its final value) `CP-067`.

**Where it strains.** Cancellation stops pending work, not work already running; use a single step's cancellation to stop a running step. Closing the scope is terminal and does not rewind results already settled.
