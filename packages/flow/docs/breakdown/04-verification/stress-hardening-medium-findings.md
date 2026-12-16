---
id: INFO-065
type: info
title: Stress-hardening medium findings
summary: Five medium determinism and audit findings, from hash-seed variance and fixed-clock races to strict JSON and failed-node visibility
date: 2026-12-15
status: current
---

# Stress-hardening medium findings

## Purpose

The engineer judging a hardening fix uses this node to see each medium finding, its disposition,
and regression evidence; without it, a determinism or audit hole has no recorded proof.

---

These findings belong to (Stress-hardening findings and dispositions) `INFO-014`.

- D1 (medium): `fixed_clock` bytes vary across hash seeds; nested dict key order and mixed sets
  are not canonical. Reference mode sorts nested mapping keys; unorderable sets sort by type and
  canonical JSON. Evidence: `test_fixed_clock_dict_order_is_hash_seed_independent` and
  `test_jsonable_mixed_set_is_deterministic`.
- D2 (medium): concurrent fixed-clock runs share one path and lose a log. Exclusive in-process
  registry; POSIX advisory file lock. Evidence: `test_concurrent_fixed_clock_runs_are_rejected`
  and `test_fixed_clock_lock_is_cross_process`.
- D3 (medium): `diff` collapses repeated identical executions, so a changed fan-out count compares
  equal. Duplicates form a multiset; the nth copy carries `occurrence: n` (first omits it), sorted
  by content. Evidence: `test_diff_sees_a_changed_number_of_identical_calls`,
  `test_diff_identical_executions_are_a_multiset_not_a_sequence`, and
  `test_diff_duplicate_identity_is_not_collapsed`.
- D4 (medium): logs emit `NaN`/`Infinity`, invalid strict JSON. `jsonable` maps non-finite floats
  to `{"float": "nan"}` (also `"inf"`/`"-inf"`); `allow_nan=False`. Evidence:
  `test_non_finite_floats_are_strict_json`.
- D5 (medium): fire-and-forget child failure leaves `Run.status` ok, with only the log knowing.
  `Run.failed_nodes` and `run_end.failed_nodes` list settled failing paths; `status` stays the root
  verdict. Evidence: `test_fire_and_forget_failure_is_listed_in_failed_nodes` and
  `test_retried_then_successful_node_is_not_a_failure`.
