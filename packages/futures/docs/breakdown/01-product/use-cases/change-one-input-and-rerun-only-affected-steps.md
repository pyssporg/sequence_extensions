---
id: CP-091
type: capability
title: Change one input and re-run only affected steps
summary: Change one named input of a built step by its parameter name, re-run only that step and its downstream dependents after a run, and refuse a change to an in-flight affected step
date: 2026-12-17
status: current
---

# Change one input and re-run only affected steps

## Purpose

The engineer holding a built graph uses this capability to change one named input and re-run only the steps that depend on it; without it, every argument variation rebuilds the graph and repeats settled work.

---

A graph may be built before all inputs are known — for a preview tool, a what-if pass, or a parameter sweep over the same structure. The caller changes one input by the parameter name the step accepts, and the change applies to the next evaluation; once a step belongs to a running evaluation, the change re-runs only that step and its downstream dependents, keeps settled upstream work, and leaves unrelated branches untouched. Changing a parameter the step does not accept is rejected, and a change that would touch a step already running is refused without corrupting the run.

**The request** is "change this one input by name, and after a run re-run only the steps that depend on it."

**The goal** is a named per-parameter change that merges with the step's other inputs, takes effect on the next evaluation, and, after a run in the same evaluation, invalidates only the changed step and its downstream dependents.

**The observable outcome** is that a named change rewires the step's dependencies while other inputs stay as they were, a later result read yields the new value, settled upstream work is kept, unrelated branches are untouched, an unknown parameter is rejected with the step's inputs unchanged, and an affected step that has started and not settled is refused without corrupting the run.

1. Before any evaluation, changing one named input takes effect on the next evaluation, recomputes dependencies, and leaves the step's other inputs unchanged.
2. Changing a parameter the step does not accept is rejected and leaves the step's inputs unchanged; a reserved option name is rejected too.
3. After a run in the same evaluation, changing one input re-runs only that step and its downstream dependents; settled upstream work is kept and unrelated branches are untouched.
4. A later result read yields the new value; stale results from the earlier evaluation do not overwrite it, and a step that returns a nested graph resolves the new nested graph without a stale edge.
5. An affected step that has started and not settled is refused without mutating its inputs or corrupting the run; after a cancelled attempt, a new input runs cleanly.

**The evidence** is `packages/futures/tests/test_override.py:19` (`test_override_maps_named_argument_onto_positional_slot`), `:31` (`test_override_maps_onto_existing_keyword_slot_and_adds_keyword`), `:47` (`test_override_handles_keyword_only_var_kwargs_and_positional_only`), `:78` (`test_override_handles_uninspectable_callable_as_keyword`), `:93` (`test_override_unknown_parameter_raises_type_error_naming_parameter`), `:100` (`test_override_rejects_reserved_option_names`), and `:106` (`test_override_pre_bind_merges_arguments_and_recomputes_dependencies`) for a named change before a run; `:119` (`test_override_after_bind_reruns_only_invalidated_subtree`), `:177` (`test_override_on_upstream_invalidates_all_downstream_nodes`), `:266` (`test_override_returned_inner_graph_survives_rerun_without_stale_edge`), and `:330` (`test_override_epoch_guard_ignores_stale_forwarded_result`) for the re-run path; `:209` (`test_override_in_flight_target_is_rejected_without_mutating_state`), `:231` (`test_override_rejects_in_flight_downstream_and_leaves_path_intact`), `:302` (`test_override_after_cancel_reruns_without_stale_attempt_completion`), and `:345` (`test_override_bound_to_unknown_pool_state_fails_cleanly`) for refusals and recovery.

**Where it fits.** Building the graph being changed is (Evaluate a dependency graph) `CP-066`; a step returning a nested graph is (Chain a returned future) `CP-067`; reading the new value is (Bound and inspect a result) `CP-068`; seeing the refreshed graph is (Inspect a graph's shape and connections) `CP-088`; keeping changes inside one evaluation is (Isolate independent evaluations) `CP-069`.

**Where it strains.** A change is per named parameter, not wholesale replacement; the legacy whole-set replacement and reset remain a separate pre-run surface described in the package reference and are not this promise. Inputs hold objects by reference, and the caller owns what those objects contain. A change is refused while any affected step has started and not settled. Only steps in the same running evaluation are re-run.
