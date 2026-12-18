---
title: Pool evaluation
summary: The capabilities a program calls to evaluate a graph, resolve returned work, and cancel evaluations
---

# Pool evaluation

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Evaluate a dependency graph](evaluate-a-dependency-graph.md) — Evaluate a dependency graph in order within a concurrency bound, resolving returned work, running shared steps once, reusing unchanged evaluations, and failing cycles visibly.
- **CP-067** [Resolve returned work to its final value](resolve-returned-work-to-its-final-value.md) — Evaluation resolves returned work recursively at the root and in inputs, runs same-graph work once, joins outside work value-only, and surfaces failures and cycles.
- **CP-076** [Cancel only work that depends on a failure](cancel-only-work-that-depends-on-a-failure.md) — A failing step's error reaches the caller unchanged, only its dependents are cancelled, independent work continues, and failure is never a value.
- **CP-092** [Re-evaluate only changed steps and dependents](re-evaluate-only-changed-steps-and-dependents.md) — After an input change or reset, the next evaluation reruns only that step and its dependents, keeping other work and blocking stale results.
- **CP-097** [Cancel an evaluation and its pending work](cancel-an-evaluation-and-its-pending-work.md) — Cancel an evaluation's pending work without disturbing other evaluations or scopes, leaving running work and a terminally closed scope.
<!-- pb:index:end -->
