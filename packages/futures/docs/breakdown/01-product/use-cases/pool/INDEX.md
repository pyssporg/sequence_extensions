---
title: Pool evaluation
summary: The capabilities a program calls to evaluate a graph, force or selectively re-run steps, and cancel evaluations
---

# Pool evaluation

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Evaluate a dependency graph](evaluate-a-dependency-graph.md) — Evaluate a dependency graph in dependency order within a concurrency bound, running shared steps once, reusing unchanged work, and resolving returned work to its final value.
- **CP-076** [Cancel only work that depends on a failure](cancel-only-work-that-depends-on-a-failure.md) — A failure reaches the caller unchanged, only its dependents are cancelled and never run, independent work continues, and a caller can identify the upstream failure behind a cancellation.
- **CP-092** [Re-evaluate only changed steps and dependents](re-evaluate-only-changed-steps-and-dependents.md) — After an input change or reset, the next evaluation reruns only the changed step and its dependents, keeping other work and preventing stale results from overwriting.
- **CP-097** [Cancel an evaluation and its pending work](cancel-an-evaluation-and-its-pending-work.md) — Cancel an evaluation's pending work while running work finishes and other evaluations continue, with no preemption and pending work never running.
- **CP-104** [Force a re-run of the full chain](force-a-re-run-of-the-full-chain.md) — Force the next evaluation to run every reachable step again without changing inputs or graph, discarding cached work and preventing stale results from overwriting.
<!-- pb:index:end -->
