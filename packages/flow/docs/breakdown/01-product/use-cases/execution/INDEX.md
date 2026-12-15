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
- **CP-025** [Verify two runs executed identically](verify-two-runs-executed-identically.md) — A re-run of the same code and inputs records the same execution facts, while order, clock, and placement stay out of those facts, so verification is an ordinary external diff
- **CP-026** [Set a flow's parameters outside the code](set-a-runs-parameters-outside-the-code.md) — Root input values and per-step policy live in one plan document; explicit values in code keep winning, plan policy overrides policy written in code, and the document starts the run without a code edit
- **CP-027** [Embed the engine in a host application](embed-the-engine-in-a-host-application.md) — A host program runs flows as a library, sets options per call, and reads each verdict in code — no service, no global configuration, no dependencies
- **CP-029** [Keep a run log byte-stable for reference storage](keep-a-run-log-byte-stable-for-reference-storage.md) — Reference mode pins run identity, timing, and record order so identical runs produce byte-identical log files
- **CP-030** [Compose nodes — a node inside a node](compose-nodes-a-node-inside-a-node.md) — A reusable sub-workflow runs as one step in a larger campaign — one run, one record, and policy that covers the whole subtree
- **CP-056** [Cancel a run](cancel-a-run.md) — An operator stops one running flow; no new work starts, pending work is skipped, and the run record ends as cancelled
- **CP-077** [Identify one occurrence among repeats](identify-one-occurrence-among-repeats.md) — A repeated submission is told apart by its 1-based instance within one name and path, so each result or failure lands on the occurrence that produced it
- **CP-078** [See the policy an attempt actually used](see-the-policy-an-attempt-actually-used.md) — Each executed record names the effective retries, delay, and timeout and, field by field, whether they came from a code override, the plan, the node, or the built-in default
- **CP-079** [Read the failure set of a run](read-the-failure-set-of-a-run.md) — The settled failing paths are visible on the run and in its closing record even when the root succeeded, and the run's status stays the root verdict
- **CP-080** [Bound nested sub-workflow policy and fan-out](bound-nested-sub-workflow-policy-and-fan-out.md) — Retry and wall-budget policy on a reused sub-workflow covers its subtree, and fan-out inside it works at one worker and is built in the parent for process workers
- **CP-081** [Match a result or failure to its occurrence](match-a-result-or-failure-to-its-occurrence.md) — A reader matches a result or failure to its path, 1-based instance, and attempt without depending on record order, while identity limits stay explicit
- **CP-082** [Pin reference-log record order and JSON stability](pin-reference-log-record-order-and-json-stability.md) — Reference mode fixes one record order, overwrites a file per run, and keeps every line valid strict JSON across mappings, mixed collections, and awkward text
- **CP-083** [Decide what to re-run from a failure set](decide-what-to-re-run-from-a-failure-set.md) — The reader re-runs from the failing paths while remembering the set holds settled failures and dependency skips, names paths not instances, and an empty set proves only no settled failure
- **CP-084** [Resolve policy precedence field by field](resolve-policy-precedence-field-by-field.md) — Code override outranks plan policy, then node keywords, then built-in defaults field by field, and a loaded plan supplies all three fields
- **CP-085** [Compare two run logs externally](compare-two-run-logs-externally.md) — The logs are plain JSON that any external tool can diff, repeated identical executions are counted, and the product ships no comparison member
<!-- pb:index:end -->
