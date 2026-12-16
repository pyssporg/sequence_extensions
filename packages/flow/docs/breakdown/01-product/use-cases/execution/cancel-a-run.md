---
id: CP-056
type: capability
title: Cancel a run
summary: An operator stops one running flow; no new work starts, pending work is skipped, and the run record ends as cancelled
date: 2026-12-10
status: current
---

# Cancel a run

## Purpose

The operator stopping a long or misconfigured campaign uses this capability to end one run without
killing the host; without it, only a timeout or process kill stops further work.

---

A long or misconfigured campaign can be stopped while it runs, leaving a complete account of where it ended. The request stops
one run without killing the host; the goal stops new work, skips what has not started, and leaves a complete cancellation record.

1. The run ends as cancelled after the operator asks it to stop; no new task starts, no failed task is
   retried, and work not started is recorded as skipped.
2. Late results do not enter the record; in thread mode a running task is not preempted, its result is
   discarded and its attempt is recorded as cancelled, while a process child is stopped.
3. One run can be cancelled without cancelling another in the same process; the record is complete when the
   run returns, names cancellation as the verdict, and cancellation is a normal outcome, not an error.
4. A hung thread still needs its timeout (`CP-019`), and a hard stop remains outside the engine.

**Evidence.** `packages/flow/tests/test_cancellation.py:17` has
`test_cancel_before_run_returns_cancelled_complete_log` (a pre-set event yields `status="cancelled"`, no error,
complete log), `test_cancel_during_run_stops_new_work_and_does_not_raise` (a running cancel returns `cancelled` with
`cancelled` and `skipped` node records), and `test_cancel_affects_only_that_run` (a stopped run leaves another run `ok`).
The mechanics are `GraphFuture.cancel()`; `packages/futures/tests/test_node_features.py:267` covers late-result discard
and child kill in `test_cancel_running_thread_discards_late_result_and_cancels_dependent` and
`test_cancel_running_process_kills_child_and_cancels_dependent` (`:306`).

The record the cancellation closes is (Audit a run) `CP-020`; keeping other runs alive is (Run flows concurrently in
one process) `CP-023`; the shell entry point is in the runner package. A running thread body cannot be interrupted, so
cancellation takes effect at the next safe point and discards its result; a process child is killed.
