---
id: CP-076
type: capability
title: Decide what a failure does
summary: A failing step's exception reaches the caller unchanged, independent work is not cancelled, and the caller decides what the failure means
date: 2026-12-14
status: current
---

# Decide what a failure does

## Purpose

The caller whose graph contains a step that may raise uses this capability to receive that error unchanged while other work proceeds; without it, a failure can pass as a value or stop work that never depended on it.

---

A step can raise, and the graph must not hide that. The caller needs the error itself, not a stand-in value, and work that does not depend on the failed step must not be thrown away. The dependency-graph facet settles only the failing step as failed and leaves the exception's meaning to the caller: it does not catch the failure into a result, retry it, or decide a verdict. A step that depends on the failure is cancelled instead of run, so it never borrows the dependency's exception.

**The request** is "show me which step failed and give me its error, without turning the failure into a value or stopping unrelated work."

**The goal** is a failure that settles one step, reaches the caller as the exception the function raised, leaves independent steps untouched, and is never converted to a successful value.

**The observable outcome** is that a raising step reports its exception on read, its successful-value check is false, the caller receives the same exception object, a non-`Exception` base exception still settles the step instead of hanging, a failure inside a returned pending result surfaces on the outer step, steps that do not depend on the failure are not cancelled, and a step that depends on the failure is cancelled instead of borrowing its exception.

1. A step whose function raises reports that exception from the result read, and its successful-value check is false.
2. The caller receives the same exception object the function raised.
3. A base exception that a worker would otherwise swallow still settles the step, so it cannot hang.
4. A failure inside a returned pending result surfaces as the outer step's failure.
5. A failure does not cancel steps that do not depend on it.
6. A step that depends on the failure is cancelled, never submitted, and its read raises `concurrent.futures.CancelledError`; cancellation reaches its own dependents.

**The evidence** is `packages/futures/tests/test_graph_future.py:166`
(`test_exception`) and `:457` (`test_has_result_false_after_exception`) for a
reported failure with no successful value;
`packages/futures/tests/test_contracts.py:182`
(`test_result_reraises_the_same_exception_object`) for exception identity; `:166`
(`test_body_keyboard_interrupt_arrives_wrapped`) for a base exception that
settles instead of hanging; and
`packages/futures/tests/test_graph_future.py:362`
(`test_chained_inner_future_raising`) for a chained failure reaching the outer
step. A cancelled dependent whose body never runs is `:584`
(`test_dependent_of_a_failed_node_is_cancelled`), transitivity is `:619`
(`test_cancellation_is_transitive_across_a_chain`), and untouched independent
work is `:649` (`test_failure_does_not_cancel_independent_siblings`). The
mechanism is
`packages/futures/src/sequence_extensions/futures/_node.py:262`, which
settles the node with the raised exception and wraps a non-`Exception` so no
future stays pending, `_node.py:272`, which copies a chained future's failure to the
outer node, `_node.py:220`, which cancels a node whose dependency failed or was
cancelled, and `_node.py:131`, which propagates the error from the result read.
Outcome 5 is pinned at `:649`
(`test_failure_does_not_cancel_independent_siblings`), and outcome 6 at `:584`,
`:619`, and `:693`
(`test_construct_only_subclass_inherits_dependency_cancellation`).

**Where it fits.** Producing the failing step is (Evaluate a dependency graph)
`CP-066`; a failure produced by returned work is (Chain a returned future)
`CP-067`; reading the failure with a time bound is (Bound and inspect a result)
`CP-068`; cancellation at evaluation end is (Keep pools isolated and graphs
acyclic) `CP-069`; sharing the failing step across dependents is (Rely on one
shared dependency) `CP-075`.

**Where it strains.** The library interprets nothing: a function that returns
an exception object as its value is a success, because payload and failure are
told apart by how they arrive, not by their type. A failure does not cancel
independent work, but it also does not wait for that work; the caller still has
to read or bind it. A dependent is cancelled rather than failed, so its read
raises `CancelledError`, not the dependency's exception. Cleanup at the end of
an evaluation can cancel queued work and discard a completion, and the library
records no verdict.
