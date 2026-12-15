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

**The goal** is to get retry and wall-budget policy for the whole sub-workflow
without repeating it on each inner step, and to keep the sub-workflow runnable
on its own.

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
3. Retry and wall-budget policy on a reused sub-workflow covers its whole
   subtree: a retry re-runs the subtree as a new attempt of the sub-workflow, a
   timeout drops late records from the abandoned subtree, and a failure is
   recorded once for the sub-workflow and once for the failing child.
4. Fan-out from a reused sub-workflow works even at a concurrency limit of one;
   work that must move to another core cannot itself start nested work, so that
   fan-out has to be started in the parent.
5. Reference-mode records stay byte-identical for identical nested fan-out under
   the rules of (Keep a run log byte-stable for reference storage) `CP-029`.

**The evidence** is `packages/flow/tests/test_nested.py` — three-level nesting, a reused
sub-workflow fanning out at a concurrency limit of one, inline fan-out inside a
step, collection forms plus a dependent step, sub-workflow retry, timeout, and
failure, a failed subtree's unfinished work, rejection of a returned collection
of unfinished results, fixed-clock nested fan-out; `packages/flow/tests/test_node.py` — a
step fans out from inside another step; asking for an unfinished result inside a
step fails with guidance; incomplete plain-result return and plain-result
dependency; exported unfinished-result types; step policy and defaults;
`packages/flow/tests/test_run.py` — one record for nested steps, nested path and parent
attempt, defaults across a nested tree, fixed-clock nested stability;
`packages/flow/tests/test_process_pool.py:195` — the test
`test_submit_and_run_inside_process_worker_are_rejected`.

**Where it fits.** Concurrent runs at the top level are
(Run flows concurrently in one process) `CP-023`; the run record's
shape is (Audit a run) `CP-020`; determinism of the comparison is
(Verify two runs executed identically) `CP-025`. The composition decision is
(Composition decision) `DR-018`, with (One-node run boundary) `DR-017`.

**Where it strains.** Work that must move to another core cannot itself start
nested work; that fan-out is built in the parent. A timeout may discard the
abandoned subtree's records.
