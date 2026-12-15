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

The team reusing a sub-workflow uses this capability to run it as one step in a
larger campaign; without it, the sub-workflow cannot stay runnable on its own or
keep one complete record when nested.

---

A reusable sub-workflow — a calibration campaign, a report phase, a model build
— runs as one step in a larger campaign, stays runnable on its own, keeps one
complete record when nested, and may itself contain another while several run
concurrently.

**The request** is "reuse this sub-workflow as one step in a larger campaign."

**The goal** is to keep the sub-workflow runnable on its own and to keep one
complete record when it is nested.

**The observable outcome** is that the whole tree is one run with one record; a
step may start other steps, and the reused sub-workflow opens no second run or
record.

1. The whole tree is one run with one record: nested steps appear under their
   parents, the reused sub-workflow still runs on its own at top level, and
   starting a second run from inside an active run is refused.
2. A step may start other steps and return their unfinished results; the step
   waits for those results while unrelated work continues, and asking for a
   result that is not ready yet tells the caller instead of deadlocking; a
   collection of unfinished results resolves while keeping its mapping and
   nesting shape and can be returned or passed to a dependent step.
3. Reference-mode records stay byte-identical for identical nested fan-out under
   the rules of (Keep a run log byte-stable for reference storage) `CP-029`.

Nested policy and fan-out at the worker boundary are (Bound nested sub-workflow policy and fan-out) `CP-080`.

**The evidence** is `packages/flow/tests/test_nested.py` — three-level nesting, inline fan-out inside a step, collection forms plus a dependent step, a failed subtree's unfinished work, rejection of a returned collection of unfinished results, fixed-clock nested fan-out; `packages/flow/tests/test_node.py` — a step fans out from inside another step; asking for an unfinished result inside a step fails with guidance; incomplete plain-result return and plain-result dependency; exported unfinished-result types; `packages/flow/tests/test_run.py` — one record for nested steps, nested path and parent attempt, fixed-clock nested stability.

**Where it fits.** Concurrent runs at the top level are (Run flows concurrently in one process) `CP-023`; the run record's shape is (Audit a run) `CP-020`; determinism of the comparison is (Verify two runs executed identically) `CP-025`. The composition and one-node run-boundary decisions are recorded in the product-wide decision archive.

**Where it strains.** A timeout may discard the abandoned subtree's records; the process-worker fan-out limit is (Bound nested sub-workflow policy and fan-out) `CP-080`.
