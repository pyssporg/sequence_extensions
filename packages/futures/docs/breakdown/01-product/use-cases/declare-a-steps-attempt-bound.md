---
id: CP-090
type: capability
title: Declare a step's attempt bound
summary: Give a step a time limit per attempt, a retry count, and a delay, stop an isolated timed-out attempt, reject an invalid declaration, and report each attempt's outcome and duration
date: 2026-12-17
status: current
---

# Declare a step's attempt bound

## Purpose

The engineer whose steps can hang or fail transiently uses this capability to declare how one attempt may run and how many attempts a step gets; without it, a stuck step blocks the graph forever and a flaky step fails the whole run.

---

A step that never returns cannot be hurried by a caller, and a step that fails once should not end the campaign. The same code and inputs must give the same verdict, so the attempt policy — time limit, retries, and the wait between them — belongs to the step, declared where the step is built. A timed-out attempt is reported as timed out even when its work cannot be interrupted; when each attempt is isolated, the timed-out attempt is stopped before the next starts.

**The request** is "run this step with a time limit and retries, and stop it if it outruns them."

**The goal** is exactly the declared attempts, each bounded, with the between-attempt wait waking on cancellation, a timed-out isolated attempt actually stopped, and each attempt reporting its outcome and duration.

**The observable outcome** is that a flaky step succeeds on retry without caller intervention, a step that outruns its time limit is reported as a timeout on every attempt, retries wait between attempts with the wait waking on cancellation, an isolated timed-out attempt is stopped before the next attempt starts, an invalid attempt declaration is rejected before any work starts, and each attempt reports its outcome and duration.

1. A step that fails transiently succeeds on a retry without caller intervention, using the declared attempt count and delay.
2. A step exceeding its per-attempt time limit reports a timeout on each attempt and fails after the declared number of attempts.
3. Attempts wait between tries, and the wait wakes if the step is cancelled.
4. An isolated timed-out attempt is stopped before the next attempt starts, even when its work cannot be interrupted; an attempt that is not isolated reports timeout while its work may continue.
5. An invalid attempt declaration is rejected before any work starts, and each attempt reports its outcome and duration; the same code and inputs give the same verdict.

**The evidence** is `packages/futures/tests/test_node_features.py:80` (`test_thread_retries_end_in_success`), `:95` (`test_thread_timeout_is_per_attempt_and_retries`), `:110` (`test_thread_timeout_exhausted_raises_timeout_error`), `:121` (`test_thread_on_attempt_reports_each_attempt_and_status`), `:169` (`test_process_retries_end_in_success`), `:176` (`test_process_timeout_kills_child_and_retries_per_attempt`), `:195` (`test_process_timeout_exhausted_raises_timeout_error`), `:331` (`test_retry_delay_wait_wakes_on_cancel_thread_mode`), `:352` (`test_retry_delay_wait_wakes_on_cancel_process_mode`), and `:395` (`test_graph_future_invalid_attempt_policy_is_rejected`); the isolated-attempt engine is `packages/futures/tests/test_process_engine.py:129` (`test_timeout_kills_the_child`), `:139` (`test_timeout_is_per_attempt`), `:149` (`test_retries_end_in_success`), and `:156` (`test_exhausted_retries_raise_the_last_failure`); the demo is `packages/futures/examples/attempts.py:184` (`process_retry`), run by `packages/futures/tests/test_examples.py:70` (`test_attempts_process_retry`).

**Where it fits.** The graph the step belongs to is (Evaluate a dependency graph) `CP-066`; waiting within a read is (Bound and inspect a result) `CP-068`; what a failed attempt means is (Decide what a failure does) `CP-076`; start and settlement observations are (Observe a step's lifecycle) `CP-089`; the verdict stays with the caller.

**Where it strains.** A time limit bounds an attempt, not the whole step across retries. Without isolated attempts, a timed-out attempt's work may keep running until it finishes; only isolated attempts can be stopped mid-work, and an isolated attempt cannot hand back another pending result. The library keeps no run record: the attempt reports belong to the caller to keep or discard.
