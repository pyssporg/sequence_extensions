---
id: INFO-066
type: info
title: Stress-hardening low findings
summary: Nine low-severity findings and documented limits, from multi-pool submission and option names to gather shapes and filter semantics
date: 2026-12-15
status: current
---

# Stress-hardening low findings

## Purpose

The engineer judging a hardening fix uses this node to see each low finding, its disposition, and
regression evidence; without it, a documented limit or small edge case has no recorded proof.

---

These findings belong to (Stress-hardening findings and dispositions) `INFO-014`.

- O1 (low): pool evaluations claim steps as they reach them; an evaluation that reaches a step
  owned by another pool evaluation is rejected whole with `BusyStepError`, cancels its own pending
  work, leaves running work to finish, and keeps already-settled results; a direct `run()` claims
  nothing and may overlap a pool evaluation. Evidence (`packages/futures/tests/test_pool.py:207`,
  `:228`, `:261`, `:340`): `test_busy_step_rejects_second_pool_evaluation_when_reached`,
  `test_busy_rejection_keeps_settled_results_and_cancels_pending`,
  `test_busy_rejection_cleans_pending_keeps_settled_and_releases_claims`, and
  `test_direct_run_is_not_claimed_by_pool_evaluation`.
- O2 (low): a node parameter named `options` cannot pass through a plan and reports a call-time `TypeError`;
  positional prefix up to `options`, keyword-only a usage error. Evidence: `test_runner_passes_an_options_parameter_positionally`,
  `test_runner_passes_options_after_other_positional_inputs`, `test_runner_rejects_keyword_only_options_as_usage_error`.
- O3 (low): `intersect`/`union` lose order, drop duplicates, reject unhashables; order-preserving dedupe,
  unhashable-safe membership, and sets ordered deterministically. Evidence: `test_intersect_preserves_order_and_dedupes`,
  `test_intersect_supports_unhashable_items`, `test_union_preserves_first_occurrence_order`, `test_union_orders_a_set_operand_deterministically`.
- O4 (low): log dict-key collisions drop entries (`{1, "1"}`); a deterministic `#<type>#n` suffix loses no entry.
  Evidence: `test_jsonable_disambiguates_dict_key_collisions`.
- O5 (low): `gather` returns mapping keys and tuple subclasses lose type; any `Mapping` resolves to a plain dict
  and orderable tuple subclasses keep type. Evidence: `test_gather_resolves_mapping_proxy`, `test_gather_resolves_user_dict`,
  `test_gather_keeps_orderable_tuple_subclass`.
- O6 (low): a nested run from a user-created thread is not detected and opens a second log; documented limit:
  `ContextVar` does not cross threads, so use the same thread or propagate context; no engine fix is possible without thread parentage.
- O7 (low): `gather` outside a run and a `RecursiveFuture.result()` read before any evaluation both raise plain `RuntimeError` with guidance.
- O8 (low): an import-time exception escapes instead of a usage-error report (exit 2); evidence `test_runner_import_time_exception_is_a_usage_error`.
- O9 (low): `filter(node=...)` also matches `run_start`; documented, so pass `record="node"`. Evidence:
  `test_filter_node_includes_run_start_unless_record_is_node`.
