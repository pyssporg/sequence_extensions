---
id: INFO-013
type: info
title: Roadmap
summary: Direction pointers for the flow engine — parallelism local and at HPC, determinism and audit, engine hygiene
date: 2026-10-14
status: current
---

# Roadmap

## Purpose

The maintainer choosing the next flow-engine direction uses this roadmap to see the open direction pointers and the layer that owns each one; without it, candidate work and shipped changes are scattered.

---

Direction: the `INFO-001` goal — parallel, deterministic, audited. This file points; it holds no state, no status, no dates, and each improvement's status lives in its own header alone.

## Direction pointers

- Parallelism: local bounded concurrency is available; worker processes for CPU-bound tasks shipped in 1.1.0; concurrent flows in one process shipped in 1.1.0; HPC runs through recipes in the runner operation layer, with no open candidate until recipe limits bite.
- Determinism and audit: retry, timeout, and verdict are set; the run log covers the record, and a payload tier for non-JSON values is `IMP-018`.
- Engine hygiene: the package split is a direction pointer; the substrate reopen pair shipped in 1.1.0 (public graph submission, pool-scoped cancellation); the flow graph/executor split and cooperative run cancellation are implemented as `IMP-040`; the futures library reframe — rename, the public surface, and generic mechanics — is implemented as `IMP-042`; phase sub-packages and dedup remain a direction pointer.

This leaf owns the direction pointers and their grouping. The goal text belongs to intent (`INFO-001`); improvement status belongs to each improvement header; current state belongs to the owning layer leaves.
