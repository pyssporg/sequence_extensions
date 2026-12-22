---
id: INFO-057
type: info
title: What flow refuses and the success measure
summary: Four refusals — zero runtime dependencies, one-way dependency, no scheduler, no replay — and a success measure spanning the flow capabilities across one diffable record per run
date: 2026-12-22
status: current
---

# What flow refuses and the success measure

## Purpose

The engineer or reviewer judging scope uses this node to see flow's four refusals and its success measure; without it, the package drifts into scheduling, dependencies, or replay.

---

`flow` refuses four things:

1. The runtime dependency set stays empty; the standard library is the only support.
2. The package depends only on the futures layer; the layer order and the one-way rule live in the repository architecture document.
3. It is not a scheduler or a distributed runtime; work stays on one machine, and HPC is reached through recipes that submit and poll, never a scheduler adapter.
4. It does not replay a run by re-execution; the record proves what ran, and re-running is a fresh run.

Success means a campaign author writes plain functions, passes pending results as arguments, and gets one diffable audit record per run without a new dependency; a caller can run parallel, isolated, and side-by-side work within bounds, cancel a run, order dependencies, apply deterministic retries and time limits, inspect and plan before running, override one occurrence with code winning, reuse a sub-campaign as one step, embed the engine, and read the run account, failure set, and run comparison from the record, with a reference-stable record opt-in. Work stays within one machine and bounded, and the caller owns every payload the engine forwards. The package's tests prove the measure; product-wide vision and success criteria stay at the product level, not here.

The one reason behind these boundaries is (Why flow exists) `INFO-056`.
