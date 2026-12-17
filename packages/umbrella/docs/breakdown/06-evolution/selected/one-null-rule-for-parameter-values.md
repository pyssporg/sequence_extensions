---
id: IMP-028
type: imp
title: One null rule for parameter values
summary: null is the value None for an optional parameter, missing for a required one, and absence is the only unset signal
date: 2026-11-13
status: selected
---

# One null rule for parameter values

## Purpose

The flow maintainer deciding how a plan represents an absent or null parameter value uses this item to bound one rule across the executor and the GUI; without it, null and missing keep conflicting interpretations.

---

Does `null` in a plan mean the value `None`, or "unset, use the default"? The current code treats them differently.

`PlanDocument.build_plan_document` and `PlanDocument.param_entry` (`packages/flow/src/sequence_extensions/flow/_internal/planning/document.py:33-50`) always emit root parameter `value` when present, emit node parameter `value` only with `values=True`, and emit `default` from the spec. `PlanBinding.root_inputs_from_plan` (`packages/flow/src/sequence_extensions/flow/_internal/planning/binding.py:30-54`) treats `"value" in entry` as present even when the value is `None`, so `value: null` on a required root parameter is accepted as `None`; only an entry lacking `value` is rejected as missing (`:42-47`). `FlowNode.apply_plan_entry` (`packages/flow/src/sequence_extensions/flow/_internal/graph.py:429-456`) applies `entry_param["value"]` including `None` to any non-read-only spec and sets `has_value=True`, while absence leaves the existing value alone. The schema's parameter `value` is unconstrained (`packages/flow/src/sequence_extensions/flow/_internal/planning/schema.py:29-44`), so `FlowExecutor.construct(..., plan=...)` (`_internal/executor.py:165-170`) does not reject `null`. The GUI still filters `None` for root values (`packages/gui/src/seq_ext_gui/engine.py:190-192`) and treats a missing node `value` as `None` in `_override_from_plan` (`:263-275`). One plan still has inconsistent null and missing behaviour, and the GUI cannot set a root parameter to `None`.

The change adopts and documents one rule: in a full document every value is present and `null` is the value `None` for an optional parameter; `null` on a required parameter is missing and rejected; in an override, absence means no change. Remove the GUI root filter so omission is expressed by omission, and stop treating a missing node `value` as `None`.

The risk is that a caller relying on `null` to reset an optional parameter to its default changes meaning. The plan document is a contract, so this needs a deliberate note in the flow reference document and the plan-document contract; the GUI alignment is a separate record in the GUI breakdown. Current gaps are that required `value: null` is accepted as `None`, "every value is present in a full document" is not enforced, and the GUI filter remains.

Acceptance: an optional parameter with `value: null` reaches the body as `None` through `FlowExecutor.construct(..., plan=...)` and through a GUI re-plan; a required parameter with `value: null` is rejected as missing (not current behaviour, which accepts it as `None`); omitting a node parameter in an override leaves the document value untouched (not current GUI behaviour, which reads the omission as `None`).
