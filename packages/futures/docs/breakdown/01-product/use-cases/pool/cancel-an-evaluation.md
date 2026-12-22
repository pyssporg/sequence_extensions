---
id: CP-097
type: capability
title: Cancel an evaluation
summary: Cancel one current evaluation's active and pending entries without touching other scopes; active Python is logically cancelled, settled outcomes survive, and rerunning creates a fresh evaluation.
date: 2026-12-18
status: current
---

# Cancel an evaluation

## Purpose

The caller stopping an evaluation uses this capability to cancel its active and pending work without disturbing other scopes; without it, stopping one evaluation leaves unwanted work running or cancels unrelated work.

---

A caller may stop an evaluation before it finishes. Cancellation ends that scope without killing the host or taking ownership of work outside the evaluation.

**The request** is "cancel this evaluation's active and pending work without disturbing other work."

**The goal** is to end one evaluation cancelled, prevent unstarted bodies, logically cancel active Python, and preserve every settled outcome.

**The observable outcome** is that one evaluation ends cancelled, pending bodies never run, active entries settle as cancelled with late results discarded, and unrelated work continues. A later request starts a fresh evaluation rather than reviving the cancelled scope.

1. Cancellation targets exactly one current evaluation's pending and active entries, including returned futures work. It never cancels overlapping direct runs, caller-owned plain futures, or other evaluations.
2. For each entry, body start and cancellation have one atomic winner. Cancellation before body start prevents the body and its retries; after body start, active Python becomes logically cancelled without preemption or joining, late settlement is discarded, retries stop, and side effects may continue.
3. Active engine-started child processes terminate and are reaped before cancellation returns; external work and caller-spawned descendants remain caller-owned.
4. Evaluation completion and cancellation have one winner. Settled outcomes survive repeated or post-completion cancellation; without a current evaluation, cancellation is a harmless, non-sticky no-op and a later fresh evaluation remains allowed.
5. A cancelled evaluation is terminal. Rerunning creates a fresh evaluation, and no fresh execution overlaps an abandoned body from the cancelled evaluation.

**Where it fits.** Evaluating the graph, including dependent cancellation on failure, is (Compose and evaluate a dependency graph) `CP-066`; cancelling one step directly is (Run and inspect one step on its own) `CP-093`; re-evaluating changed work is (Control re-evaluation of a graph) `CP-092`.

**Where it strains.** Graceful drain is not cancellation. Active Python is not preempted or joined, and its side effects may continue. Cancellation is not rollback. Stopping one current step execution directly is (Run and inspect one step on its own) `CP-093`.
