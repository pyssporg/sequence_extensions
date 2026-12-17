---
id: CP-090
type: capability
title: Declare a step's attempt bound
summary: Give a step a time limit per attempt and a retry count, in a child process when the work cannot be stopped by abandoning a thread
date: 2026-12-17
status: current
---

# Declare a step's attempt bound

## Purpose

The engineer whose steps can hang or fail transiently uses this capability to declare how one attempt may run and how many attempts one step gets; without it, a stuck step blocks the graph forever and a flaky step fails the whole run.

---

A step that never returns cannot be hurried by a thread, and a step that fails once should not end the campaign. The same code and inputs must give the same verdict, so the attempt policy — time limit, retries, and the wait between them — belongs to the step, declared where the step is built. When the work itself cannot be interrupted, each attempt runs in its own child process so an attempt can be stopped for real.

**The request** is "run this step with a time limit and retries, and stop it if it outruns them."

**The goal** is exactly the declared attempts, each bounded, with the between-attempt wait waking on cancellation — and a process-backed attempt whose child can be killed when the deadline passes.

**The observable outcome** is that a flaky step succeeds on retry without caller intervention, a step that outruns its timeout is reported as a timeout on every attempt, retries wait between attempts with the wait waking on cancellation, and in the child-process path a timed-out attempt's child is stopped before the next attempt starts.

1. A step that fails transiently succeeds on a retry without caller intervention.
2. A step exceeding its per-attempt timeout reports a timeout on each attempt and fails after the declared number of attempts.
3. Attempts wait between tries, and the wait wakes if the step is cancelled.
4. In the child-process path, a timed-out attempt's child is stopped and the next attempt starts in a fresh child; one child per attempt.
5. An invalid attempt declaration is rejected before any work starts, and each attempt reports its outcome and duration.

**The evidence** is `packages/futures/tests/test_node_features.py:80` (`test_thread_retries_end_in_success`), `:95` (`test_thread_timeout_is_per_attempt_and_retries`), `:110` (`test_thread_timeout_exhausted_raises_timeout_error`), `:121` (`test_thread_on_attempt_reports_each_attempt_and_status`), `:169` (`test_process_retries_end_in_success`), `:176` (`test_process_timeout_kills_child_and_retries_per_attempt`), `:195` (`test_process_timeout_exhausted_raises_timeout_error`), `:395` (`test_graph_future_invalid_attempt_policy_is_rejected`), the engine-level suite `packages/futures/tests/test_process_engine.py`, and the demo at `packages/futures/examples/attempts.py:184` (`process_retry`).

**Where it fits.** The graph the step belongs to is (Evaluate a dependency graph) `CP-066`; waiting within a read is (Bound and inspect a result) `CP-068`; what a failed attempt means is (Decide what a failure does) `CP-076`; per-node start/end observations are (Observe a step's lifecycle) `CP-089`; the verdict stays with the caller.

**Where it strains.** A timeout bounds an attempt, not the whole step across retries. A thread-backed attempt cannot be interrupted mid-body; only the child-process path stops work already started, and it demands spawn-picklable bodies, arguments, and module-level access — a node body there must not return a future. The library keeps no run record: the attempt reports belong to the caller to keep or discard. In process mode the body runs in a fresh interpreter each attempt, so imports and filesystem state are the caller's to manage.
