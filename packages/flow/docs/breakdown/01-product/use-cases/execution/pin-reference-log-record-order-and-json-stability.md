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

The pipeline owner comparing golden log files uses this capability to keep record order and every JSON
line stable across runs; without it, completion order, mixed containers, and awkward text change the
bytes.

---

In reference mode the engine writes records in one fixed order and keeps every line valid strict JSON across runs,
including nested mappings, mixed-type collections, and awkward text. The request is a stored reference log byte-stable
across concurrent and serial runs; the goal is a record sequence and JSON lines unchanged by completion order or container shape.

1. Records appear in one fixed order independent of when work finished, so the same run writes the same
   sequence; two identical runs produce byte-identical files whether work ran concurrently or in series.
2. Every line is valid JSON and stays stable across runs, including nested mappings, mixed-type
   collections, and awkward text.

**Evidence.** `packages/flow/tests/test_runlog.py:230` has
`test_reference_mode_orders_nodes_by_path_and_attempt`; `:55` has
`test_jsonable_mixed_set_falls_back_to_canonical_order`; `:260` has
`test_reference_mode_orders_identical_inputs_by_instance`; `packages/flow/tests/test_hardening.py:91`
has `test_non_finite_floats_are_strict_json` and `:43` has
`test_surrogate_and_broken_str_results_are_logged`; `packages/flow/tests/test_nested.py:195` has
`test_fixed_clock_concurrent_fanout_is_byte_stable`; `packages/flow/tests/e2e/test_flows.py:91` has
`test_the_same_flow_gives_the_same_bytes_twice`.

The opt-in switch, run pinning, and one-file overwrite are (Keep a run log byte-stable for reference storage) `CP-029`;
semantic comparison is (Verify two runs executed identically) `CP-025`; nested fan-out byte stability is (Compose nodes — a
node inside a node) `CP-030`. The pins cover identity, timing, placement, and order, not execution facts; a changed run differs.
