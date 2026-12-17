---
id: CP-055
type: capability
title: Save and load an inspection plan
summary: Persist the opened scope, inputs, and step settings; restore them later
date: 2026-12-10
status: current
---

# Save and load an inspection plan

## Purpose

The program author resuming an inspection uses this capability to save its plan and load it in another process; without it, the chosen scope and inputs are lost.

---

A caller saves the inspected flow as a plan and later rebuilds it from that plan in a later session. The plan is the portable inspection state: which steps were opened, the inputs, and the settings each step will run with. It carries no inspection values. Loading restores the same opened scope and inputs; the opened-step rule is (Control what an inspection may execute) `CP-049`, and the run boundary is (Inspect a flow before a run) `CP-045`.

**The request** is "save this inspection so I can load it later."

**The goal** is to resume the chosen inspection without deciding every step again.

**The observable outcome** is that saving and loading restores the opened scope, the inputs, and per-step settings; no inspection value is saved.

1. The saved plan records which steps were opened, the inputs, and per-step settings.
2. It carries no inspection values.
3. Loading it elsewhere restores the same inspection.

**The evidence** is `packages/flow/tests/test_plan_document.py::test_export_plan_is_flow_plan_3_without_executor_settings` and `test_export_plan_values_true_keeps_node_values_and_read_only_reasons` (the inspection export carries scope, settings, and root inputs and omits per-node values); `test_export_plan_deterministic_and_writes_plain_json`; `test_construct_from_plan_round_trips_and_decodes_paths`, `test_construct_from_plan_path_and_root_input_named_plan`, and `test_auto_resolve_export_plan_and_load` (loading restores the graph, `auto_resolve` scope, values, and paths); `test_construct_plan_rejects_unknown_input_node_setting_and_missing_required`; and `packages/flow/tests/test_plan_schema.py::test_schema_names_flow_plan_3_and_validates_export_plan` and `test_schema_rejects_invalid_documents` (published schema validation).

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045`, (Control what an inspection may execute) `CP-049`, and (Re-inspect a flow with new parameters) `CP-051`; the saved plan is an ordinary file.

**Where it strains.** A saved plan can drift from the code, a step left unopened stays unopened, and the plan is neither a run record nor a snapshot of values.
