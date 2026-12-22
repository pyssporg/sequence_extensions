---
id: INFO-056
type: info
title: Uniform cancellation policy
summary: One cancellation rule for current execution scopes with explicit start ordering active-work outcomes and ownership
date: 2026-12-22
status: current
---

# Uniform cancellation policy

## Purpose

The maintainer changing cancellation uses this policy to choose one behavior for every execution scope; without it, step, evaluation, and calling-layer cancellation can acquire conflicting meanings.

---

Cancellation has one rule, and scope changes only its blast radius. This is the canonical policy for every package. Futures owns exact execution mechanics; a calling layer delegates its owned futures or evaluations and adds only its own verdict, audit, and lifecycle promises. Observable step, evaluation, and lifecycle promises are (Run and inspect one step on its own) `CP-093`, (Cancel an evaluation) `CP-097`, and (Observe a step's lifecycle) `CP-089`.

1. **One operation, one scope.** Cancellation targets one current step or evaluation and leaves other scopes untouched. Repeated or post-completion cancellation is harmless. Without a current execution it returns false and leaves no sticky state; a later fresh execution remains allowed. Settled outcomes never rewind.
2. **One start order.** Body entry and cancellation have one atomic winner. Cancellation first prevents the body, retries, and lifecycle observations. Body entry first makes the execution active and emits start followed by exactly one logical settlement. Worker claiming or scheduling is not body entry.
3. **One active-work rule.** Active Python becomes logically cancelled without preemption or joining. Late settlement is discarded and side effects may continue. Engine-started process children terminate and reap before cancellation returns. External work and user-spawned descendants remain caller-owned.
4. **One terminal scope.** Cancellation and completion have one winner. Evaluation cancellation covers its exact pending and active entries, including returned futures work, but never cancels overlapping direct runs or plain futures owned by the caller. Logical outcome delivery does not release a step claim while its abandoned body executes. A cancelled scope is terminal; rerun creates a fresh evaluation and must not overlap abandoned work.
5. **Hard stop is separate.** Hard process termination may leave an incomplete record. Operating-system signal translation belongs to the host, which chooses cooperative cancellation or hard stop. Task failure is not an operator cancellation request.

Evaluation cancellation uses each entry's exact raw outcome, generation, and execution. It never cancels through the latest public node state, because direct execution may overlap a pool evaluation. Cancellation commits before process termination and runs outside internal locks. `pool.close()` remains cancellation followed by executor shutdown and wait.

Graceful drain is not cancellation; requiring it needs a separate operation and decision. Cancellation is not rollback. An audited run's complete record, root-result verdict, and same-graph rerun guard belong to the calling run layer. Any pending-only evaluation exception or latest-node cancellation path violates this policy.
