---
id: CP-030
type: capability
title: Compose nodes — a node inside a node
summary: A reusable sub-workflow runs as one step in a larger campaign — one run, one record, and policy that covers the whole subtree
date: 2026-10-21
status: current
---

# Compose nodes — a node inside a node

## Purpose

The team reusing a sub-workflow uses this capability to run it as one step in a larger campaign;
without it, the sub-workflow cannot stay runnable on its own or keep one complete record when nested.

---

A reusable sub-workflow — a calibration campaign, a report phase, a model build — runs as one step in a larger campaign, stays
runnable on its own, keeps one complete record when nested, and may itself contain another while several run concurrently. The
request is to reuse it as one step; the goal is to keep it runnable on its own with one complete record when nested.

1. The whole tree is one run with one record: nested steps appear under their parents, the reused
   sub-workflow still runs on its own at top level, and starting a second run inside an active run is refused.
2. A step may start other steps and return their unfinished results; it waits for those while unrelated work
   continues, asking for an unready result tells the caller instead of deadlocking, and a collection of unfinished
   results resolves while keeping its mapping and nesting shape and can be returned or passed to a dependent step.
3. Reference-mode records stay byte-identical for identical nested fan-out under the rules of (Keep a run log byte-stable for reference storage) `CP-029`.

Nested policy and fan-out at the worker boundary are (Bound nested sub-workflow policy and fan-out) `CP-080`.
**Evidence:** `packages/flow/tests/test_nested.py:18` covers three-level nesting, inline fan-out inside a step, collection
forms plus a dependent step, a failed subtree's unfinished work, rejection of a returned collection of unfinished results, and
fixed-clock nested fan-out; `packages/flow/tests/test_node.py:237` covers a step fanning out from inside another step,
guidance on asking for an unfinished result, incomplete plain-result return and dependency, and exported unfinished-result types;
`packages/flow/tests/test_run.py:303` covers one record for nested steps, nested path and parent attempt, and fixed-clock nested stability.

Concurrent runs at top level are (Run flows concurrently in one process) `CP-023`; the run record's shape is (Audit a run)
`CP-020`; comparison determinism is (Verify two runs executed identically) `CP-025`. Composition and one-node run-boundary
decisions are recorded in the product-wide decision archive. A timeout may discard the abandoned subtree's records; the
process-worker fan-out limit is (Bound nested sub-workflow policy and fan-out) `CP-080`.
