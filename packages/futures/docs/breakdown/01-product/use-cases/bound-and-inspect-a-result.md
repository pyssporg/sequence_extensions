---
id: CP-068
type: capability
title: Bound and inspect a result
summary: Wait for a step with a time bound, tell a ready value from failure, cancellation, and still-pending work, and read the outcome later without losing work or rerunning
date: 2026-12-17
status: current
---

# Bound and inspect a result

## Purpose

The caller waiting on a long step uses this capability to bound the wait and tell success, failure, cancellation, and still-pending apart; without it, a wait can hang or a failure looks like a missing value.

---

A caller may need a result now, may be willing to wait only a short time, and may need to know why a step produced no value. The answer must distinguish a finished value, a failure, a cancellation, and work that is still running, and a bounded wait must not throw the work away. A later read of the same step reports the outcome without running the step again.

**The request** is "tell me whether this step is finished, failed, cancelled, or still running, and stop waiting after my limit."

**The goal** is a bounded wait that returns the value when it is ready, reports a timeout when the bound expires, exposes a failure, reports cancellation, and leaves the step available for a later read.

**The observable outcome** is that a completed step returns its value, a timeout ends one wait while the step continues and a later read returns the value, a failed step reports its failure with no successful value, a cancelled step reports cancellation, and a later read of a finished step does not rerun it.

1. A completed step returns its value, including through a wait bound long enough to cover it.
2. A wait that exceeds its bound reports a timeout without stopping the step; a later read still returns the value.
3. A failed step reports the failure on read, its success check is false, and no successful value is exposed.
4. A cancelled step reports cancellation on read, and the success check is false.
5. Reading a step that has settled reports the same outcome without running it again.

**The evidence** is `packages/futures/tests/test_graph_future.py:566` (`test_result_timeout`), `:257` (`test_pool_result_timeout_param`) for a bounded wait that leaves the step pending and readable, `:508` (`test_future_passthroughs`), `:494` (`test_succeeded`), `:464` (`test_succeeded_false_after_exception`), and `:166` (`test_exception`) for outcome reads, `:672` (`test_cancelled_dependent_read_raises_cancelled_error`) for a cancelled read, and `:303` (`test_bind_is_idempotent`) for a repeated request that runs the step once.

**Where it fits.** Producing the step being inspected is (Evaluate a dependency graph) `CP-066`; a step that forwards another result is (Chain a returned future) `CP-067`; cancellation scope is (Isolate independent evaluations) `CP-069`.

**Where it strains.** A timeout bounds the wait, not the work; the step keeps running until it finishes or its evaluation is cleaned up. Inspection does not cancel, retry, or record anything. Reading a step does not start a step that no evaluation has requested.
