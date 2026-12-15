---
id: INFO-057
type: info
title: What flow refuses and the success measure
summary: Four refusals — zero runtime dependencies, one-way import, no scheduler, no replay — and a success measure of plain functions with one diffable log
date: 2026-12-15
status: current
---

# What flow refuses and the success measure

## Purpose

The engineer or reviewer judging scope uses this node to see flow's four refusals and its success measure; without it, the package drifts into scheduling, dependencies, or replay.

---

`flow` refuses four things:

1. The runtime dependency set stays empty; the standard library is the only support.
2. The package imports and declares only the futures library; the layer order and the one-way rule live in the repository architecture document.
3. It is not a scheduler or a distributed runtime; HPC is reached through recipes that submit and poll.
4. It does not replay a run by re-execution; the log proves what ran, and re-running is a fresh run.

Success means a flow author writes plain functions, passes futures as arguments, and gets one diffable JSON-lines log per run without a new dependency; `packages/flow/tests/` covers the package; the product-wide vision and success criteria stay at the product level, not here. Parallelism stays in process and bounded, and the caller owns every payload the engine forwards.

The one reason behind these boundaries is (Why flow exists) `INFO-056`.
