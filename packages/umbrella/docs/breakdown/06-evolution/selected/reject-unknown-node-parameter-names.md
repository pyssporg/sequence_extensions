---
id: IMP-026
type: imp
title: Reject unknown node parameter names
summary: A parameter name the node signature does not accept fails at injection time instead of reaching the body or being swallowed by **kwargs
date: 2026-11-13
status: selected
---

# Reject unknown node parameter names

## Purpose

The flow maintainer deciding whether a plan may name an unknown node parameter uses this item to bound the failure contract and its current gaps; without it, a plan could silently reach a body or be swallowed by a keyword escape.

---

Does a plan that names a parameter the node signature does not accept fail, naming the key, instead of reaching the body? The requirement says an unknown node parameter must fail before execution, naming the offending key.

Current code: `FlowExecutor.override` rejects a name with no parameter spec (`packages/flow/src/sequence_extensions/flow/_internal/executor.py:303-305`); `PlanBinding.prepare_plan` resolves each plan node against the reachable node functions and rejects any parameter name absent from the signature unless the function declares `**kwargs` (`packages/flow/src/sequence_extensions/flow/_internal/planning/binding.py:57-74`, using `PlanBinding.signature_param_specs` and `PlanBinding.has_var_keyword` at `:14-27`); it also rejects unknown root inputs (`:60-62`, `:48-52`). Parameter specs are built only from signature parameters (`packages/flow/src/sequence_extensions/flow/_internal/params.py:71-152`), and `FlowNode.apply_plan_entry` applies only names with a matching spec (`packages/flow/src/sequence_extensions/flow/_internal/graph.py:429-456`). The plan fails in `FlowExecutor.construct(..., plan=...)` before any node body runs, naming the parameter and node; `FlowExecutor.override` fails at override time.

The change is implemented: plan binding validates node parameter names against the node signature, and `FlowExecutor.override` validates against the node's specs. The `**kwargs` escape hatch is deliberate (`binding.py:22-27`, `:71`).

Risk: a plan that only worked because a `**kwargs` body swallowed a key is affected only when the signature does not declare `**kwargs`. The residual difference from the original acceptance is that the plan error names the parameter and node, not the occurrence's path/instance identity, and it fails at plan binding before execution rather than at injection.

Acceptance: a key absent from both the signature and `**kwargs` raises before execution with node and key named, and the node body does not run; a `**kwargs` node still accepts it; plans produced by `FlowExecutor.export_plan` and parameter edits made through `FlowExecutor.override` are unaffected.

Proposed status: implemented, so this item moves to `implemented/`; status is left `selected` pending the owner's move.
