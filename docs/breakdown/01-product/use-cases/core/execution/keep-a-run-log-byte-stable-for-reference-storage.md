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

Reference mode pins run identity, timing, placement, and record order so that
identical runs produce byte-identical log files, opt-in while normal runs keep
real timestamps.

**The request** is "store run logs as golden reference files in git without the
tree churning."

**The goal** is to keep execution facts real — what ran, where in the step tree,
on which inputs, with which outcome — and to keep the mode opt-in so normal runs
still carry real timestamps.

**The observable outcome** is that reference mode is off by default and turning
it on affects only the top-level run.

1. Reference mode is off by default; turning it on pins one run's identity,
   engine-written timing, placement, and record order.
2. The run identity pins to a fixed name, so a sequential reference run
   overwrites the same file with no accumulation, while two concurrent reference
   writers are refused.
3. Records are written at close in canonical order — run start, steps by
   nesting path, parent attempt, attempt, and inputs, run end — with sequence
   numbers assigned in that order.
4. Nested mapping keys are sorted, mixed-type sets are ordered, and every line
   is strict JSON so a lone surrogate cannot break a write.
5. Two identical runs produce byte-identical files in both concurrency modes
   alike; a reference run rejects run-level retries, and nested fan-out is
   ordered by nesting path, parent attempt, attempt, and inputs.

**The evidence** is `tests/flow/test_runlog.py` — reference buffering, pinned
timing and placement, canonical order; `tests/flow/test_run.py` — fixed-clock
identity, timing, order, nested stability, and rejected run-level retries;
`tests/flow/test_hardening.py` — cross-process fixed clock and mixed-set order;
`tests/e2e/test_flows.py` — the same flow gives the same bytes twice.

**Where it fits.** Semantic comparison of two runs is
(Verify two runs executed identically) `CP-025`; the decision and its trade-offs
are (Reference-mode decision) `DR-016`.

**Where it strains.** Reference mode is opt-in and writes to a fixed file name;
normal runs keep real timestamps and placement, so only a reference run is
byte-stable.
