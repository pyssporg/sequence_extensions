---
id: INFO-001
type: info
title: 00-intent — Vision & Goals
summary: Vision, goal, requirements, and success criteria — parallel, deterministic, audited campaign execution, local or at HPC through recipes
date: 2026-12-22
status: current
---

# 00-intent — Vision & Goals

## Purpose

The maintainer or integrator deciding why the workspace exists uses this node to see its vision, goal, and requirements; without it, direction and success criteria have no single owner.

---

The workspace exists so campaign execution is parallel, deterministic, and auditable, local or at HPC through recipes. "Verify what happened" outranks "re-run what happened": the audit record a run leaves is the product, and campaigns stay ordinary Python functions and loops with no workflow language to learn.

The goal is an embeddable library with zero runtime dependencies on Python >= 3.11: independent work runs concurrently within a caller-chosen bound; work may be isolated so it can be stopped; several campaigns run side by side; dependencies order work; retry, backoff, and time limits yield deterministic verdicts; and one complete record captures every attempt, skip, failure, effective policy, occurrence identity, and optional payload capture. A caller can plan and inspect a campaign before running it, adjust inputs and per-occurrence policy with explicit code winning, cancel remaining work, reuse a sub-campaign as one step, compare runs or keep a reference-stable record, read a failure set apart from the root verdict, embed the engine with per-call settings, and reach HPC through recipes rather than scheduler adapters.

The requirements are bounded concurrency, a complete record at return, zero runtime dependencies, a pre-run description that executes nothing, and inspection that opens only permitted work and writes no record.

Success means a simulated campaign runs in parallel, retries its flaky case, and leaves a complete verified record; a caller can compose and evaluate dependency graphs, inspect and validate them, trace failures, stop pending work, and re-evaluate only affected work; and every use case delivers its observable outcome without hidden state or a second execution model.
