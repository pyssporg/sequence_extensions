---
id: CP-086
type: capability
title: See the settable inputs of a flow before a run
summary: Every settable input on the flow and each step appears with its type, required flag, and default, and a value supplied by another step is not settable
date: 2026-12-15
status: current
---

# See the settable inputs of a flow before a run

## Purpose

The operator tuning a campaign uses this capability to see every settable input on the flow and each step with its type, required flag, and default; without it, tuning is guessed from code or a failed run.

---

The pre-run plan describes the values that will feed the flow and every
settable input on the flow and each step with its type, whether it is required,
and its default; a value supplied by another step is not a settable input.

**The request** is "what can I tune on the flow and each step before it runs?"

**The goal** is a complete input surface with the type, required flag, and
default of every settable input, without naming a dependency-supplied value as
settable.

**The observable outcome** is that every settable input on the flow and each
step appears in the plan with its type, whether it is required, and its default,
and a value supplied by another step is not a settable input.

1. Every settable input on the flow and each step appears with its type, whether
   it is required, and its default.
2. A value supplied by another step is not a settable input.
3. The same flow and inputs give the same input list, as part of the plan owned by (See a flow before it runs) `CP-031`.

**The evidence** is `packages/flow/tests/test_plan_document.py` —
`test_export_is_flow_plan_3_without_executor_settings`,
`test_export_values_true_keeps_node_values_and_read_only_reasons`, and
`test_construct_plan_rejects_unknown_input_node_setting_and_missing_required`;
`packages/flow/tests/test_plan_schema.py` — the published schema validation.

**Where it fits.** The plan's shape and run-order visibility are (See a flow before it runs) `CP-031`; setting root inputs and step policy is (Set a flow's parameters outside the code) `CP-026`; choosing values for the inputs is (Override an input for one node occurrence) `CP-033`.

**Where it strains.** The plan lists settable inputs for the inputs it was
given; changing the inputs can change the shape, and the run record remains the
executed truth (See what a run did) `CP-024`.
