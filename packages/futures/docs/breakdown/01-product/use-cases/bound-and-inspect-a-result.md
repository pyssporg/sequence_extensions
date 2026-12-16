---
id: CP-068
type: capability
title: Bound and inspect a result
summary: Wait for a value with a time bound, tell success from failure or cancellation, and read the failure without losing the pending work
date: 2026-12-10
status: current
---

# Bound and inspect a result

## Purpose

The caller waiting on a long step uses this capability to bound the wait and tell success, failure, cancellation, and still-pending apart; without it, a wait can hang or a failure looks like a missing value.

---

A caller may need a result now, may be willing to wait only a short time, and may need to know why a step produced no value. The answer must distinguish a finished value, a failure, a cancellation, and work that is still running, and a bounded wait must not throw the work away.

**The request** is "tell me whether this step is finished, failed, or still running, and stop waiting after my limit."

**The goal** is an inspection that returns the value when it is ready, reports a timeout when the bound expires, exposes a failure, and leaves the step available for a later read.

**The observable outcome** is that a completed step returns its value, a timeout ends one wait while the step continues, a failed step reports its failure and has no successful value, and a callback registered before completion runs once.

1. A completed step returns its value, including through a time bound long enough to cover it.
2. A wait that exceeds its bound reports a timeout without stopping the step; a later read still returns the value.
3. A failed step reports the failure on read and exposes it for inspection, with its success check false.
4. Completion, cancellation, and the successful-value check agree with the step's actual state.
5. A callback registered before completion runs once when the step finishes.

**The evidence** is `packages/futures/tests/test_graph_future.py:166` (`test_exception`), `:257` (`test_pool_result_timeout_param`), `:559` (`test_result_timeout`), `:501` (`test_future_passthroughs`), `:487` (`test_has_result`), `:457` (`test_has_result_false_after_exception`), and `:344` (`test_pool_shutdown_with_pending_nodes`).

**Where it fits.** Producing the step being inspected is (Evaluate a dependency graph) `CP-066`; a step that forwards another result is (Chain a returned future) `CP-067`; cancellation scope is (Keep pools isolated and graphs acyclic) `CP-069`.

**Where it strains.** A timeout bounds the wait, not the work; the step keeps running until it finishes or its evaluation is cleaned up. Inspection does not cancel, retry, or record anything.
