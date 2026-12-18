---
title: Pool evaluation
summary: The capabilities a program calls to evaluate a graph, resolve returned work, and cancel evaluations
---

# Pool evaluation

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Evaluate a dependency graph](evaluate-a-dependency-graph.md) — Run a requested graph in dependency order, overlap independent branches within a concurrency bound, run a shared step once per evaluation, reuse an unchanged evaluation, and fail a cycle visibly.
- **CP-067** [Resolve returned work to its final value](resolve-returned-work-to-its-final-value.md) — An evaluation resolves returned work recursively to its final value at the root and in inputs, evaluates same-graph work once, joins outside pending work value-only, surfaces inner failures, and fails visibly on a cycle.
- **CP-076** [Cancel only work that depends on a failure](cancel-only-work-that-depends-on-a-failure.md) — A failing step's error reaches the caller unchanged, its dependents are cancelled transitively, independent work continues, and the failure is never converted to a value.
- **CP-092** [Re-evaluate only changed steps and dependents](re-evaluate-only-changed-steps-and-dependents.md) — After a change or reset on an evaluated graph, the next evaluation reruns only that step and its dependents, keeps settled upstream and unrelated branches, replaces its returned inner graph, and blocks stale results.
- **CP-097** [Cancel an evaluation and its pending work](cancel-an-evaluation-and-its-pending-work.md) — Cancel an evaluation's pending work without disturbing other evaluations or scopes, leaving running work in place and a closed scope accepting no new work.
<!-- pb:index:end -->
