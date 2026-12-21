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
- **CP-018** [Order dependent tasks](order-dependent-tasks-general-dag.md) — Steps may depend on other steps in any shape, joins and diamonds included; dependencies finish first, shared upstreams run once, cycles are rejected when declared, and a failed dependency blocks its dependents
- **CP-019** [Retry, back off, and bound a task](retry-back-off-and-bound-a-task.md) — A flaky step is tried again after a pause; a hanging step is cut off by a per-attempt wall-clock budget
- **CP-020** [Audit a run](audit-a-run.md) — Every run leaves one complete, ordered record — each attempt, each skip, the run's verdict, and optional payload references, readable with plain tools
- **CP-021** [Bound the concurrency](bound-the-concurrency.md) — Concurrent work never exceeds a limit the caller chooses; a caller may instead share one budget across several runs, and the budget remains usable after each run
- **CP-022** [Run CPU-bound tasks in parallel](run-cpu-bound-tasks-in-parallel.md) — Compute-heavy tasks run on several cores of one machine at the same time, without rewriting the campaign or losing its record
- **CP-023** [Run flows concurrently in one process](run-flows-concurrently-in-one-process.md) — Several campaigns run at the same time in one process without interfering with each other
- **CP-024** [See what a run did](see-what-a-run-did.md) — A finished or failed run reads back as a compact per-step account of what ran, what failed, what never started, and how it ended, with records selectable and plain
- **CP-025** [Verify two runs executed identically](verify-two-runs-executed-identically.md) — Same code and inputs record the same execution facts, timing and completion order do not obscure them, and verification is an ordinary external diff
- **CP-026** [Set a flow's parameters outside the code](set-a-runs-parameters-outside-the-code.md) — A run's root inputs and per-step retry, backoff, timeout, and payload capture are set outside the code; outside policy beats step policy, explicit code values win, and the run starts without a code edit
- **CP-027** [Embed the engine in a host application](embed-the-engine-in-a-host-application.md) — A host program runs flows as a library and reads each verdict in code, with no service, no global configuration, and no runtime dependencies
- **CP-029** [Keep a run log byte-stable for reference storage](keep-a-run-log-byte-stable-for-reference-storage.md) — A pipeline or test owner can store a reference run log that is byte-identical across identical runs while normal runs keep real timing
- **CP-030** [Reuse a sub-workflow as one step](compose-nodes-a-node-inside-a-node.md) — A reusable sub-workflow runs as one step in a larger campaign, stays runnable on its own, and yields one complete record when nested
- **CP-056** [Cancel a run](cancel-a-run.md) — An operator stops one running flow; no new work starts, pending work is skipped, and the run record ends as cancelled
- **CP-077** [Identify one occurrence among repeats](identify-one-occurrence-among-repeats.md) — Repeated submissions of one step are told apart by a stable identity matched to the submission, not by record order
- **CP-078** [See the policy an attempt actually used](see-the-policy-an-attempt-actually-used.md) — Each executed attempt's record shows the effective retry count, pause, time limit, and payload-capture switch, and where each value came from
- **CP-079** [Read the failure set of a run](read-the-failure-set-of-a-run.md) — A run's settled failures and dependency-blocked skips are readable even when the root succeeded, while the root verdict stays separate
- **CP-080** [Apply node policy and fan out from a reusable sub-workflow](bound-nested-sub-workflow-policy-and-fan-out.md) — Node policy set on a reused sub-workflow bounds that node's own attempt; inner steps and returned work need their own policy to be bounded, and fan-out inside it works at a concurrency limit of one
- **CP-081** [Match a result or failure to its occurrence](match-a-result-or-failure-to-its-occurrence.md) — A reader can match a result or failure to the one occurrence that produced it without relying on record order, while identity limits stay explicit
- **CP-082** [Store reference logs reproducibly](pin-reference-log-record-order-and-json-stability.md) — A stored reference log keeps the same bytes across identical runs, including awkward result values, while normal logs stay real
- **CP-083** [Decide what to re-run from a failure set](decide-what-to-re-run-from-a-failure-set.md) — An engineer decides what to re-run from the failure list, which holds settled failures and dependency skips, never retried successes or cancelled work, and an empty list proves only no settled failure
- **CP-084** [Know which policy setting wins](resolve-policy-precedence-field-by-field.md) — Explicit code outranks an external plan, which outranks the step's own declaration, which outranks the built-in default, separately for retry count, pause, time limit, and payload capture
- **CP-085** [Compare two run logs externally](compare-two-run-logs-externally.md) — A reviewer can diff two plain, exportable run logs with ordinary tools; repeated executions stay distinct and the product ships no comparison feature
- **CP-087** [Export run arguments and outputs for documentation and debugging](export-run-arguments-and-outputs-for-documentation-and-debugging.md) — Captured argument and output values can be read or exported as plain JSON files beside the run record for documentation and debugging
<!-- pb:index:end -->
