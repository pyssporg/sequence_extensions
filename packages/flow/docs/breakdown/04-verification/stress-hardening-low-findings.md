---
id: INFO-066
type: info
title: Stress-hardening low findings
summary: Nine low-severity findings and documented limits, from cross-pool binding and option names to gather shapes and filter semantics
date: 2026-12-15
status: current
---

# Stress-hardening low findings

## Purpose

The engineer judging a hardening fix uses this node to see each low finding, its disposition, and
regression evidence; without it, a documented limit or small edge case has no recorded proof.

---

These findings belong to (Stress-hardening findings and dispositions) `INFO-014`.

- O1 (low): cross-pool bind cancels another pool's node; bind raises `ValueError` and the owner keeps
  running. Evidence: `test_cross_pool_bind_is_rejected_without_cancelling_the_owner`.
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
- O7 (low): `gather` outside a run and unbound `GraphFuture.result()` block forever; both raise `RuntimeError` with guidance.
  Evidence: `test_gather_outside_a_run_raises`, `test_unbound_graph_future_result_raises`.
- O8 (low): an import-time exception escapes instead of a usage-error report (exit 2); evidence `test_runner_import_time_exception_is_a_usage_error`.
- O9 (low): `filter(node=...)` also matches `run_start`; documented, so pass `record="node"`. Evidence:
  `test_filter_node_includes_run_start_unless_record_is_node`.
