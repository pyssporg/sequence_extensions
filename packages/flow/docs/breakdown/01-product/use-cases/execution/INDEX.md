---
title: Execution
summary: The execution use cases — authoring, concurrency, cancellation, ordering, policy, audit, parameters, embedding, logs, composition
---

# Execution

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-016** [Define a flow in Python](define-a-flow-in-python.md) — An engineer authors a campaign as ordinary Python — functions, calls, returns; no schema, no XML
- **CP-017** [Run a campaign in parallel within a chosen budget](run-independent-tasks-concurrently.md) — Independent steps in one run overlap within a caller-chosen concurrency limit, a shared budget stays usable across runs, and the run returns only after all launched work finishes
- **CP-018** [Order dependent tasks](order-dependent-tasks-general-dag.md) — A run orders dependent steps by declared dependencies in any shape; a failed dependency's dependents are recorded as skipped, and a cyclic dependency is refused rather than executed
- **CP-019** [Retry, back off, and bound a task](retry-back-off-and-bound-a-task.md) — Declared retry, pause, and per-attempt time limits reach the run's verdict and ordered attempt record, with nested policy bounded to its own attempt
- **CP-020** [Audit a run](audit-a-run.md) — Every run leaves one complete, ordered record — each attempt, each skip, the run's verdict, each executed attempt's effective policy, stable occurrence identity, and optional payload sidecars, readable with plain tools
- **CP-022** [Run CPU-bound tasks in parallel](run-cpu-bound-tasks-in-parallel.md) — Compute-heavy tasks run in separate processes on several cores of one machine at the same time, without rewriting the campaign or losing its record
- **CP-023** [Run flows concurrently in one process](run-flows-concurrently-in-one-process.md) — Separate graphs run concurrently while each graph excludes overlapping runs through finalization and abandoned work
- **CP-024** [See what a run did](see-what-a-run-did.md) — A finished or failed run reads back as a compact per-step account of what ran, what failed, what never started, and how it ended, with records selectable and plain
- **CP-025** [Verify two runs executed identically](verify-two-runs-executed-identically.md) — Same code and inputs record the same execution facts, timing and completion order do not obscure them, and verification is an ordinary external diff over plain logs
- **CP-026** [Set a flow's parameters outside the code](set-a-runs-parameters-outside-the-code.md) — A run's root inputs and per-step retry, pause, time limit, and payload capture are set outside the code, with explicit code outranking the plan, the plan outranking the step declaration, and the declaration outranking the built-in default, value by value, without a code edit
- **CP-027** [Embed the flow engine in a host application](embed-the-engine-in-a-host-application.md) — A host program embeds the flow engine directly as a library, with per-call settings, no service or global configuration, and no runtime dependencies
- **CP-029** [Keep a run log byte-stable for reference storage](keep-a-run-log-byte-stable-for-reference-storage.md) — A pipeline or test owner can store a reference run log that is byte-identical across identical runs, including awkward result values, while normal runs keep real timing
- **CP-030** [Reuse a sub-workflow as one step](compose-nodes-a-node-inside-a-node.md) — A reusable sub-workflow runs as one step in a larger campaign, stays runnable on its own, and yields one complete record when nested
- **CP-056** [Cancel a run](cancel-a-run.md) — An operator stops one flow run with one cancellation or completion verdict, no later task starts, reaped process attempts, abandoned Python calls, no overlapping same-graph rerun, and a complete record
- **CP-079** [Read the failure set of a run](read-the-failure-set-of-a-run.md) — A run's settled failures and dependency-blocked skips are readable at step level even when the root succeeded, while the root verdict stays separate
<!-- pb:index:end -->
