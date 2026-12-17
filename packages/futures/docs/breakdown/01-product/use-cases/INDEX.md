---
title: Use cases
summary: The capabilities a program calls through the dependency-graph substrate
---

# Use cases

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Evaluate a dependency graph](evaluate-a-dependency-graph.md) — Run steps in dependency order, with independent steps overlapping and only the requested graph evaluated
- **CP-067** [Chain a returned future](chain-a-returned-future.md) — A step may return another pending result, and its value is forwarded as the step's value, including a pending result produced outside the graph
- **CP-068** [Bound and inspect a result](bound-and-inspect-a-result.md) — Wait for a value with a time bound, tell success from failure or cancellation, and read the failure without losing the pending work
- **CP-069** [Keep pools isolated and graphs acyclic](keep-pools-isolated-and-graphs-acyclic.md) — Independent evaluations in one process cancel only their own work, a cycle fails instead of hanging, and steps never run without a request
- **CP-075** [Rely on one shared dependency](rely-on-one-shared-dependency.md) — A dependency consumed by several dependents is evaluated once and each dependent receives the same settled value; re-requesting the same evaluation adds no node and re-runs no settled step
- **CP-076** [Decide what a failure does](decide-what-a-failure-does.md) — A failing step's exception reaches the caller unchanged, independent work is not cancelled, and the caller decides what the failure means
- **CP-077** [Cancel dependents of a failed step](cancel-dependents-of-a-failed-step.md) — A step that depends on a failed or cancelled step is cancelled, never submitted, and cancels its own dependents; its read raises CancelledError instead of borrowing the dependency's exception
- **CP-088** [Inspect a graph's shape](inspect-a-graphs-shape.md) — See a built graph's steps and their connections, in evaluation order, without executing anything
- **CP-089** [Observe a step's lifecycle](observe-a-steps-lifecycle.md) — Learn when each step starts, ends, and fails, without wrapping or editing the steps
- **CP-090** [Declare a step's attempt bound](declare-a-steps-attempt-bound.md) — Give a step a time limit per attempt and a retry count, in a child process when the work cannot be stopped by abandoning a thread
- **CP-091** [Adjust a built node's arguments before it runs](adjust-a-built-nodes-arguments.md) — Replace a built step's inputs, or put them back to what it was built with, up until an evaluation claims it
- **CP-092** [Understand a returned future's inner graph](understand-a-returned-futures-inner-graph.md) — See inside the work a step hands back — the inner graph's shape before it runs, its value by driving it inline
<!-- pb:index:end -->
