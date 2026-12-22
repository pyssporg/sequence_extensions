---
title: Pool evaluation
summary: The capabilities a program calls to compose and evaluate a graph, control re-evaluation, and cancel evaluations
---

# Pool evaluation

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Compose and evaluate a dependency graph](evaluate-a-dependency-graph.md) — Compose a graph by passing futures as inputs and evaluate it in dependency order within a concurrency bound, running shared steps once, reusing unchanged work, resolving returned work, and isolating failures.
- **CP-092** [Control re-evaluation of a graph](re-evaluate-only-changed-steps-and-dependents.md) — Overwrite or reset one input, clear one step's run state, or force a rerun without changing the graph; the next evaluation reruns only affected work and stale results cannot overwrite.
- **CP-097** [Cancel an evaluation](cancel-an-evaluation.md) — Cancel one current evaluation's active and pending entries without touching other scopes; active Python is logically cancelled, settled outcomes survive, and rerunning creates a fresh evaluation.
<!-- pb:index:end -->
