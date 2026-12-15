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
   or in series.

**The evidence** is `packages/flow/tests/test_runlog.py` —
`test_jsonable_mixed_set_falls_back_to_canonical_order`,
`test_reference_mode_buffers_until_close`,
`test_reference_mode_pins_timing_and_orders_canonically`,
`test_reference_mode_orders_nodes_by_path_and_attempt`, and
`test_reference_mode_orders_identical_inputs_by_instance`;
`packages/flow/tests/test_run.py` —
`test_fixed_clock_pins_identity_timing_order_and_bytes` and
`test_fixed_clock_rejects_concurrent_same_path`;
`packages/flow/tests/test_hardening.py::test_non_finite_floats_are_strict_json`
and `test_surrogate_and_broken_str_results_are_logged`;
`packages/flow/tests/test_nested.py::test_fixed_clock_concurrent_fanout_is_byte_stable`;
`packages/flow/tests/e2e/test_flows.py::test_the_same_flow_gives_the_same_bytes_twice`.

**Where it fits.** Semantic comparison of two runs is
(Verify two runs executed identically) `CP-025`; byte stability of nested fan-out
is (Compose nodes — a node inside a node) `CP-030`; the decision and its
trade-offs are (Reference-mode decision) `DR-016`.

**Where it strains.** Reference mode is opt-in and overwrites one file per run;
normal runs keep real timestamps and placement, so only a reference run is
byte-stable.
