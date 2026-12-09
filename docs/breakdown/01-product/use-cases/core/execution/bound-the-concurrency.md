---
id: CP-021
type: capability
title: Bound the concurrency
summary: Concurrent nodes never exceed a limit the caller chooses; a caller may instead supply one shared pool that serves several runs
date: 2026-10-14
status: current
---

# Bound the concurrency

## Purpose

The engineer whose licence server allows only eight simulators uses this capability to cap concurrent nodes and to share one pool across runs; without it, the run exceeds the licence and leaves a caller-owned pool unusable.

---

Concurrent nodes never exceed a limit the caller chooses, and a caller may instead bring one shared pool that serves several runs and stays usable after each.

- The request is "do not exceed the eight simulators the licence allows."
- The goal is to cap concurrent nodes at a caller-chosen limit and to keep a caller-supplied shared pool usable across runs.
- The observable outcome is that a limit of one serializes two 0.1 s nodes to at least 0.2 s; two sequential runs share one caller-supplied pool that stays usable after each; and a shared-pool value the run cannot use is rejected by `RunOptions` before the run starts.
- The evidence is `tests/flow/test_run.py::test_max_workers_bounds_concurrency`; `tests/flow/test_run.py::test_caller_owned_pool_is_reused_and_not_settled`; `tests/flow/test_run.py::test_caller_owned_pool_is_drained_not_settled_on_error`.
- Where it fits: independent tasks running at the same time is (Run independent tasks concurrently) `CP-017`.
- Where it strains: how the need is met belongs to (Shipped surface) `INFO-002` and (Engine design) `INFO-011`.
