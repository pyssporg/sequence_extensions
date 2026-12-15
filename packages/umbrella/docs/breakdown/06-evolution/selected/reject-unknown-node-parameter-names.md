---
id: IMP-026
type: imp
title: Reject unknown node parameter names
summary: A parameter name the node signature does not accept fails at injection time instead of reaching the body or being swallowed by **kwargs
date: 2026-11-13
status: selected
---

# Reject unknown node parameter names

- **Question:** Does a plan that names a parameter the node signature does not accept fail, naming the key, instead of reaching the body?
- **Evidence:** `CP-026` requires an unknown node parameter to fail before execution, naming the offending key. Current code: `FlowExecutor.override` rejects a name with no parameter spec (`packages/flow/src/sequence_extensions/flow/_executor.py:321-324`); `prepare_plan` resolves each plan node against the reachable node functions and rejects any parameter name absent from the signature unless the function declares `**kwargs` (`packages/flow/src/sequence_extensions/flow/_planning/binding.py:53-70`, using `_signature_param_specs` and `_has_var_keyword` at `:10-23`); it also rejects unknown root inputs (`:56-58`, `:44-48`). Parameter specs are built only from signature parameters (`packages/flow/src/sequence_extensions/flow/_params.py:62-147`), and `FlowNode._apply_plan_entry` applies only names with a matching spec (`packages/flow/src/sequence_extensions/flow/_graph.py:423-450`). The plan fails in `FlowExecutor.construct(..., plan=...)` before any node body runs, naming the parameter and node; `override` fails at override time.
- **Change:** Implemented: plan binding validates node parameter names against the node signature; `override` validates against the node's specs. The `**kwargs` escape hatch is deliberate (`binding.py:18-23`, `:67`).
- **Risk:** A plan that only worked because a `**kwargs` body swallowed a key is only affected when the signature does not declare `**kwargs`. Residual difference from the original acceptance: the plan error names the parameter and node, not the occurrence's path/instance identity, and it fails at plan binding before execution rather than at injection.
- **Acceptance:** A key absent from both the signature and `**kwargs` raises before execution with node and key named, and the node body does not run; a `**kwargs` node still accepts it; plans produced by `FlowExecutor.export` and parameter edits made through `override` are unaffected.
- **Proposed status:** implemented (move to `implemented/`); status left `selected` pending the owner's move.
