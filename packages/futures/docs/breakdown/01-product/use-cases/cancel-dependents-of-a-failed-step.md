---
id: CP-077
type: capability
title: Cancel dependents of a failed step
summary: A step that depends on a failed or cancelled step is cancelled, never submitted, and cancels its own dependents; its read raises CancelledError instead of borrowing the dependency's exception
date: 2026-12-15
status: current
---

# Cancel dependents of a failed step

## Purpose

The caller whose graph has steps downstream of a failure uses this capability to have those dependents cancelled instead of run; without it, a dependent borrows an exception that was never its own or keeps waiting.

---

A step whose dependency settled with an exception, or was itself cancelled, is never submitted: its own future is cancelled, its body never runs, and no exception is borrowed. Cancellation reaches its own dependents by the same rule.

**The request** is "don't run steps that depend on a failed step and don't give them the dependency's exception."

**The goal** is cancellation of every dependent downstream of a failure, with each dependent's read reporting cancellation rather than the upstream exception.

**The observable outcome** is that a dependent of a failed node is cancelled and its body never runs, cancellation is transitive across a chain, a construct-only subclass inherits the same dependency cancellation, and a dependent's read raises `concurrent.futures.CancelledError`.

1. A step that depends on the failure is cancelled, never submitted, and its read raises `concurrent.futures.CancelledError`.
2. Cancellation reaches its own dependents across a chain.
3. A construct-only subclass inherits dependency cancellation.

**The evidence** is `packages/futures/tests/test_graph_future.py:584` (`test_dependent_of_a_failed_node_is_cancelled`), `:619` (`test_cancellation_is_transitive_across_a_chain`), and `:693` (`test_construct_only_subclass_inherits_dependency_cancellation`). The mechanism is `packages/futures/src/sequence_extensions/futures/_internal/node.py:220`, which cancels a node whose dependency failed or was cancelled.

**Where it fits.** The failure that triggers cancellation is (Decide what a failure does) `CP-076`; producing the failing step is (Evaluate a dependency graph) `CP-066`; a failure from returned work is (Chain a returned future) `CP-067`; cleanup at evaluation end is (Keep pools isolated and graphs acyclic) `CP-069`.

**Where it strains.** A dependent is cancelled rather than failed, so its read raises `CancelledError`, not the dependency's exception; the library records no verdict about the cancelled work.
