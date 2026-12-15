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

Record order, JSON line stability, and byte identity are (Pin reference-log record order and JSON stability) `CP-082`.

**The evidence** is `packages/flow/tests/test_runlog.py` —
`test_reference_mode_buffers_until_close` and
`test_reference_mode_pins_timing_and_orders_canonically`;
`packages/flow/tests/test_run.py` —
`test_fixed_clock_pins_identity_timing_order_and_bytes` and
`test_fixed_clock_rejects_concurrent_same_path`.

**Where it fits.** Semantic comparison of two runs is
(Verify two runs executed identically) `CP-025`; byte stability of nested fan-out
is (Compose nodes — a node inside a node) `CP-030`. The reference-mode decision is recorded in the product-wide decision archive.

**Where it strains.** Reference mode is opt-in and overwrites one file per run;
normal runs keep real timestamps and placement, so only a reference run is
byte-stable.
