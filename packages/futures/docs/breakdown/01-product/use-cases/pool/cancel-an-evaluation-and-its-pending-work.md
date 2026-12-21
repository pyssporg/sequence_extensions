---
id: CP-097
type: capability
title: Cancel an evaluation and its pending work
summary: Cancel an evaluation's pending work while running work finishes and other evaluations continue, with no preemption and pending work never running.
date: 2026-12-18
status: current
---

# Cancel an evaluation and its pending work

## Purpose

The caller stopping an evaluation uses this capability to cancel its pending work without disturbing other evaluations; without it, stopping one evaluation leaves queued work to run or affects unrelated work.

---

A caller may stop an evaluation before all its work begins. Cancelling stops the evaluation's scheduled work that has not started and never preempts work already running; only work this evaluation scheduled is affected, and other evaluations continue.

**The request** is "stop this evaluation's pending work without disturbing other evaluations."

**The goal** is cancellation of the evaluation's pending work, with running work left to finish, other evaluations continuing, and pending work never running.

**The observable outcome** is that a caller can stop one evaluation's pending work while running work finishes and other evaluations continue unaffected.

1. Cancelling stops work the evaluation scheduled that has not started; pending work never runs.
2. Work already running is not preempted and finishes.
3. Only work this evaluation scheduled is cancelled; other evaluations continue and keep their results.
4. Cancellation is not a verdict or record; the caller reads each step's result or cancellation and decides what it means.

**Where it fits.** Evaluating the graph, including dependent cancellation on failure, is (Compose and evaluate a dependency graph) `CP-066`; cancelling one step directly is (Run and inspect one step on its own) `CP-093`; re-evaluating changed work is (Control re-evaluation of a graph) `CP-092`.

**Where it strains.** Cancellation stops pending work, not work already running; stopping one running step directly is (Run and inspect one step on its own) `CP-093`. Cancelling does not rewind results already settled.
