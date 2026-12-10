---
title: Execution
summary: The execution use cases — authoring, concurrency, cancellation, ordering, policy, audit, parameters, embedding, logs, composition
---

# Execution

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-016** [Define a flow in Python](define-a-flow-in-python.md) — An engineer authors a campaign as ordinary Python — functions, calls, returns; no schema, no XML
- **CP-017** [Run independent tasks concurrently](run-independent-tasks-concurrently.md) — Independent steps inside one run execute at the same time; the run returns only once every step has finished
- **CP-018** [Order dependent tasks — general DAG](order-dependent-tasks-general-dag.md) — Steps may depend on other steps in any shape, joins and diamonds included; a dependent step receives its dependency's result; cycles are rejected at declaration
- **CP-019** [Retry, back off, and bound a task](retry-back-off-and-bound-a-task.md) — A flaky step is tried again after a pause; a hanging step is cut off by a per-attempt wall-clock budget
- **CP-020** [Audit a run](audit-a-run.md) — Every run leaves one complete, ordered record — each attempt, each skip, and the run's verdict, readable with plain tools
- **CP-021** [Bound the concurrency](bound-the-concurrency.md) — Concurrent work never exceeds a limit the caller chooses; a caller may instead share one budget that serves several runs without being shut down by any one
- **CP-022** [Run CPU-bound tasks in parallel](run-cpu-bound-tasks-in-parallel.md) — Compute-heavy tasks run on several cores of one machine at the same time, without rewriting the campaign or losing its record
- **CP-023** [Run flows concurrently in one process](run-flows-concurrently-in-one-process.md) — Several campaigns run at the same time in one process without interfering with each other
- **CP-024** [See what a run did](see-what-a-run-did.md) — A completed run read back at a glance — per task the attempts, the statuses, and the time spent, plus the run's verdict — without reading raw records
- **CP-025** [Verify two runs executed identically](verify-two-runs-executed-identically.md) — Same code and same inputs must execute the same — every step, every attempt, same outcomes — with completion order, clock readings, and placement never counting as differences
- **CP-026** [Set a run's parameters outside the code](set-a-runs-parameters-outside-the-code.md) — Run options, per-step policy, and root inputs live in one plan document; explicit values keep winning, plan policy overrides policy written in code, and the document launches the run without a code change
- **CP-027** [Embed the engine in a host application](embed-the-engine-in-a-host-application.md) — A host program runs flows as a library, sets options per call, and reads each verdict in code — no service, no global configuration, no dependencies
- **CP-029** [Keep a run log byte-stable for reference storage](keep-a-run-log-byte-stable-for-reference-storage.md) — Reference mode pins run identity, timing, and record order so identical runs produce byte-identical log files
- **CP-030** [Compose nodes — a node inside a node](compose-nodes-a-node-inside-a-node.md) — A reusable sub-workflow runs as one step in a larger campaign — one run, one record, and policy that covers the whole subtree
- **CP-056** [Cancel a run](cancel-a-run.md) — An operator stops one running flow; no new work starts, pending work is skipped, and the run record ends as cancelled
<!-- pb:index:end -->
