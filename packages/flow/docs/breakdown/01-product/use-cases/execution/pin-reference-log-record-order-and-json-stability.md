---
id: CP-082
type: capability
title: Pin reference-log record order and JSON stability
summary: Reference mode fixes one record order, overwrites a file per run, and keeps every line valid strict JSON across mappings, mixed collections, and awkward text
date: 2026-12-15
status: current
---

# Pin reference-log record order and JSON stability

## Purpose

The pipeline owner comparing golden log files uses this capability to keep record order and every JSON line stable across runs; without it, completion order, mixed containers, and awkward text change the bytes.

---

In reference mode the engine writes records in one fixed order and keeps every
line valid strict JSON across runs, including nested mappings, mixed-type
collections, and awkward text.

**The request** is "keep the stored reference log byte-stable across concurrent
and serial runs."

**The goal** is a record sequence and JSON lines that do not change with
completion order or container shape.

**The observable outcome** is that records appear in one fixed order that does
not depend on when work finished, and two identical runs produce byte-identical
files whether work ran concurrently or in series.

1. Records appear in one fixed order that does not depend on when work finished,
   so the same run always writes the same sequence.
2. Every line is valid JSON and stays stable across runs, including nested
   mappings, mixed-type collections, and awkward text.
3. Two identical runs produce byte-identical files whether work ran concurrently
   or in series.

**The evidence** is `packages/flow/tests/test_runlog.py` —
`test_jsonable_mixed_set_falls_back_to_canonical_order`,
`test_reference_mode_orders_nodes_by_path_and_attempt`, and
`test_reference_mode_orders_identical_inputs_by_instance`;
`packages/flow/tests/test_hardening.py::test_non_finite_floats_are_strict_json`
and `test_surrogate_and_broken_str_results_are_logged`;
`packages/flow/tests/test_nested.py::test_fixed_clock_concurrent_fanout_is_byte_stable`;
`packages/flow/tests/e2e/test_flows.py::test_the_same_flow_gives_the_same_bytes_twice`.

**Where it fits.** The opt-in switch, run pinning, and one-file overwrite are
(Keep a run log byte-stable for reference storage) `CP-029`; semantic comparison
of two runs is (Verify two runs executed identically) `CP-025`; byte stability of
nested fan-out is (Compose nodes — a node inside a node) `CP-030`.

**Where it strains.** The pins cover identity, timing, placement, and order, not
the execution facts themselves; a changed run produces different bytes.
