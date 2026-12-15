---
title: Use cases
summary: The capabilities a program calls through the dependency-graph substrate
---

# Use cases

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Evaluate a dependency graph](evaluate-a-dependency-graph.md) — Run steps in dependency order, with each shared step executed once, independent steps overlapping, and only the requested graph evaluated
- **CP-067** [Chain a returned future](chain-a-returned-future.md) — A step may return another pending result, and its value is forwarded as the step's value, including a pending result produced outside the graph
- **CP-068** [Bound and inspect a result](bound-and-inspect-a-result.md) — Wait for a value with a time bound, tell success from failure or cancellation, and read the failure without losing the pending work
- **CP-069** [Keep pools isolated and graphs acyclic](keep-pools-isolated-and-graphs-acyclic.md) — Independent evaluations in one process cancel only their own work, a cycle fails instead of hanging, and steps never run without a request
- **CP-075** [Rely on one shared dependency](rely-on-one-shared-dependency.md) — A dependency consumed by several dependents is evaluated once and each dependent receives the same settled value; rebinding or re-wiring neither adds a node nor re-runs a settled step
- **CP-076** [Decide what a failure does](decide-what-a-failure-does.md) — A failing step's exception reaches the caller unchanged, independent work is not cancelled, and the caller decides what the failure means
- **CP-077** [Cancel dependents of a failed step](cancel-dependents-of-a-failed-step.md) — A step that depends on a failed or cancelled step is cancelled, never submitted, and cancels its own dependents; its read raises CancelledError instead of borrowing the dependency's exception
- **CP-078** [Forward a returned pending result](forward-a-returned-pending-result.md) — A step that returns another pending result has that result forwarded as its own without a worker awaiting twice; a returned plain Future is joined without blocking, though its return path has no dedicated test
<!-- pb:index:end -->
