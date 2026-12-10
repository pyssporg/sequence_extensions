---
id: CP-029
type: capability
title: Keep a run log byte-stable for reference storage
summary: Reference mode pins run identity, timing, and record order so identical runs produce byte-identical log files
date: 2026-10-19
status: current
---

# Keep a run log byte-stable for reference storage

## Purpose

The pipeline or test-suite owner storing golden log files uses this capability
to make identical runs produce identical files; without it, run identity, clock
readings, durations, and completion order dirty the tree.

---

An opt-in reference mode pins run identity, timing, placement, and record order
so that identical runs produce byte-identical log files, while normal runs keep
real values.

**The request** is "store run logs as golden reference files in git without the
tree churning."

**The goal** is to keep execution facts real — what ran, where in the step tree,
on which inputs, with which outcome — and to keep the mode opt-in so normal runs
still carry real timestamps.

**The observable outcome** is that reference mode is off by default and turning
it on affects only the top-level run.

1. Reference mode is off by default; turning it on pins one run's identity,
   engine-written timing, placement, and record order.
2. A sequential reference run overwrites the same file with no accumulation,
   while two concurrent reference runs are refused.
3. Records appear in one fixed order that does not depend on when work finished,
   so the same run always writes the same sequence.
4. Every line is valid JSON and stays stable across runs, including nested
   mappings, mixed-type collections, and awkward text.
5. Two identical runs produce byte-identical files whether work ran concurrently
   or in series, and a reference run rejects run-level retries.

**The evidence** is `packages/flow/tests/test_runlog.py` — pinned timing and placement,
canonical order; `packages/flow/tests/test_run.py` — fixed-clock identity, timing, order,
nested stability, and rejected run-level retries;
`packages/flow/tests/test_hardening.py` — cross-process fixed clock and mixed-set order;
`packages/flow/tests/e2e/test_flows.py` — the same flow gives the same bytes twice.

**Where it fits.** Semantic comparison of two runs is
(Verify two runs executed identically) `CP-025`; byte stability of nested fan-out
is (Compose nodes — a node inside a node) `CP-030`; the decision and its
trade-offs are (Reference-mode decision) `DR-016`.

**Where it strains.** Reference mode is opt-in and overwrites one file per run;
normal runs keep real timestamps and placement, so only a reference run is
byte-stable.
