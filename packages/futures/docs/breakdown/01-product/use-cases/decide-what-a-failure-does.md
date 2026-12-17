---
id: CP-076
type: capability
title: Decide what a failure does
summary: A failing step's error reaches the caller unchanged and never as a value, its dependents cancel transitively, and independent work continues
date: 2026-12-17
status: current
---

# Decide what a failure does

## Purpose

The caller whose graph contains a step that may fail uses this capability to receive that error unchanged while unrelated work proceeds; without it, a failure can pass as a value or stop work that never depended on it.

---

A step can fail, and the graph must not hide that. The caller needs the error itself, not a stand-in value, and work that does not depend on the failed step must not be thrown away. A step that depends on a failure or a cancellation is cancelled instead of run, so it never borrows the upstream error; that cancellation reaches its own dependents. The library does not catch the failure into a result, retry it, or decide a verdict; the caller decides what the failure means.

**The request** is "show me which step failed and give me its error, without turning the failure into a value or stopping unrelated work."

**The goal** is a failure that settles one step, reaches the caller as the error the step raised, cancels only downstream dependents, leaves independent steps untouched, and is never converted to a successful value.

**The observable outcome** is that a failing step reports its error on read, its success check is false, the caller receives the same error object, a failure that would otherwise stop the execution path still settles the step instead of hanging, dependents of a failed or cancelled step report cancellation and never run, and steps that do not depend on the failure complete.

1. A step that fails reports that error on read, and its success check is false.
2. The caller receives the same error object the step raised.
3. A failure that would otherwise escape the execution path still settles the step, so it cannot hang.
4. Dependents of a failed or cancelled step are cancelled transitively, never run, and report cancellation rather than the upstream error.
5. A failure does not cancel or disturb steps that do not depend on it.

**The evidence** is `packages/futures/tests/test_graph_future.py:166` (`test_exception`) and `:464` (`test_succeeded_false_after_exception`) for a reported failure with no successful value; `packages/futures/tests/test_contracts.py:249` (`test_body_keyboard_interrupt_arrives_wrapped`) and `:265` (`test_result_reraises_the_same_exception_object`); and `packages/futures/tests/test_graph_future.py:362` (`test_chained_inner_future_raising`), `:591` (`test_dependent_of_a_failed_node_is_cancelled`), `:626` (`test_cancellation_is_transitive_across_a_chain`), `:672` (`test_cancelled_dependent_read_raises_cancelled_error`), `:700` (`test_construct_only_subclass_inherits_dependency_cancellation`), and `:656` (`test_failure_does_not_cancel_independent_siblings`).

**Where it fits.** Producing the failing step is (Evaluate a dependency graph) `CP-066`; failure from returned work is (Chain a returned future) `CP-067`; reading the failure with a time bound is (Bound and inspect a result) `CP-068`; cancellation at evaluation end is (Isolate independent evaluations) `CP-069`; retrying an attempt is (Declare a step's attempt bound) `CP-090`.

**Where it strains.** The library interprets nothing: a step that returns an error object as its value succeeds, because payload and failure are told apart by how they arrive, not by their type. A failure does not cancel independent work, but it also does not wait for that work; the caller still has to read it. A dependent reports cancellation, not the upstream failure. The library records no verdict.
