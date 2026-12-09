---
title: Execution
summary: The execution use cases — authoring, concurrency, ordering, policy, audit, parameters, embedding, shell, logs, composition
---

# Execution

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with pb-registers. -->
- **CP-016** [Define a flow in Python](define-a-flow-in-python.md) — An engineer authors a campaign as ordinary Python — functions, calls, returns; no schema, no XML
- **CP-017** [Run independent tasks concurrently](run-independent-tasks-concurrently.md) — Independent nodes inside one run execute at the same time; the run returns only once every node has finished
- **CP-018** [Order dependent tasks — general DAG](order-dependent-tasks-general-dag.md) — Nodes may depend on other nodes in any shape, joins and diamonds included; a dependent node receives its dependency's result; cycles are rejected at declaration
- **CP-019** [Retry, back off, and bound a task](retry-back-off-and-bound-a-task.md) — A flaky node is tried again after a pause; a hanging node is cut off by a per-attempt wall-clock budget
- **CP-020** [Audit a run](audit-a-run.md) — Every run leaves one complete, ordered record — each attempt, each skip, and the run's verdict, readable with plain tools
- **CP-021** [Bound the concurrency](bound-the-concurrency.md) — Concurrent nodes never exceed a limit the caller chooses; a caller may instead supply one shared pool that serves several runs
- **CP-022** [Run CPU-bound tasks in parallel](run-cpu-bound-tasks-in-parallel.md) — Compute-heavy tasks run on several cores of one machine at the same time, without rewriting the campaign or losing its record
- **CP-023** [Run flows concurrently in one process](run-flows-concurrently-in-one-process.md) — Several campaigns run at the same time in one process without interfering with each other
- **CP-024** [See what a run did](see-what-a-run-did.md) — A completed run read back at a glance — per task the attempts, the statuses, and the time spent, plus the run's verdict — without reading raw records
- **CP-025** [Verify two runs executed identically](verify-two-runs-executed-identically.md) — Same code and same inputs must execute the same — every node, every attempt, same outcomes — with completion order, clock readings, and worker identity never counting as differences
- **CP-026** [Set a run's parameters outside the code](set-a-runs-parameters-outside-the-code.md) — Run options, per-node policy, and root inputs live in one flow-plan/2 JSON document; explicit parameter values keep winning, plan policy overrides decorator policy, and the document launches the run without a code change
- **CP-027** [Embed the engine in a host application](embed-the-engine-in-a-host-application.md) — Host application calls execute_flow with per-call RunOptions, reads the returned Run — no service, no global configuration, no dependencies
- **CP-028** [Start runs from a shell or pipeline](start-runs-from-a-shell-or-pipeline.md) — Make, CI, cron, and batch scripts start flows through flow-runner, select the root with --flow, branch on exit codes, keep the run log as the artifact
- **CP-029** [Keep a run log byte-stable for reference storage](keep-a-run-log-byte-stable-for-reference-storage.md) — Reference mode: fixed_clock pins run id, timing, worker, and record order — identical runs produce byte-identical log files
- **CP-030** [Compose nodes — a node inside a node](compose-nodes-a-node-inside-a-node.md) — A reusable node tree runs as a step in a larger node tree — one run, one log, future-first fan-out, and composite policy for the subtree
<!-- pb:index:end -->
