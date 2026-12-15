---
id: INFO-001
type: info
title: 00-intent — Vision & Goals
summary: Vision, goal, requirements, and success criteria — parallel, deterministic, audited campaign execution, local or at HPC
date: 2026-10-14
status: current
---

# 00-intent — Vision & Goals

## Purpose

The maintainer or integrator deciding why the workspace exists uses this node to see its vision, goal, and requirements; without it, direction and success criteria have no single owner.

---

The workspace exists to make campaign execution parallel, deterministic, and fully audited, local or at HPC. "Verify what happened" outranks "re-run what happened": the run log is the product, and campaigns stay ordinary Python functions, loops, and decorators with no representation to learn.

The goal is a zero-dependency, embeddable mini flow engine with local bounded parallelism (worker threads by default, worker processes for CPU-bound tasks, and flows run side by side in one process), HPC through recipes rather than adapters (a task that sbatches and polls, with no scheduler integration), deterministic operations (retry, backoff, and timeout declared on the task so the same code and inputs give the same verdict), and audit of every attempt, failure, and skip in one JSON-lines file per run that is complete the moment a flow returns.

The requirements are that independent tasks run concurrently with bounded concurrency, the run log is complete the moment a flow returns, the workspace has zero runtime dependencies on Python >= 3.11, and a construct-only plan pass yields the pre-execution DAG and its parameter surface without executing any node.

The success criteria are that a six-case simulated campaign runs parallel, retries its flaky case, and yields one verdict plus a complete audit log, and that the audit log is diffable, greppable, and readable without the code beside it.
