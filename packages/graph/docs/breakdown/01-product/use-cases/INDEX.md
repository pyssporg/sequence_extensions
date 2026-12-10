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
<!-- pb:index:end -->
