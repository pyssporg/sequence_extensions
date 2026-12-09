---
id: CP-026
type: capability
title: Set a run's parameters outside the code
date: 2026-10-16
status: current
summary: Run options, per-node policy, and root inputs live in one flow-plan/2 JSON document; explicit parameter values keep winning, plan policy overrides decorator policy, and the document launches the run without a code change
---

# Set a run's parameters outside the code

## Purpose

The operator tuning tonight's campaign without a Python edit uses this capability to set run options, root inputs, and per-node policy in one document; without it, every change requires a code edit and a redeploy.

---

Run options, per-node policy, and root inputs live in one `flow-plan/2` JSON document that launches the run without a code change, while explicit parameter values keep winning and plan policy overrides decorator policy.

- The request is "tune retries, timeout, worker count, summary mode, and the root's inputs for tonight's campaign without editing Python."
- The goal is to keep explicit keywords in code winning while a plan's per-node policy is the supported override.
- The observable outcome is that one `flow-plan/2` JSON document carries the run `options` (max workers, summary, fixed clock, run-level retries/backoff/timeout), the root parameters with values, and every node's effective `policy` and parameters, with omitted option keys keeping concrete defaults; the document does not select the flow, which the GUI dropdown or `--flow NAME` chooses; a plan node policy beats an explicit `@node` keyword while `RunOptions.node_defaults` and the built-in default fill the rest; `execute_plan` builds `RunOptions`, the root kwargs, and the node registry from the document, with no process-wide configuration and no import-order constraint; an unknown root parameter, node, node parameter, policy key, or option key fails before execution, naming the offending key; and `flow-runner PLAN.json --module MODULE [--flow NAME] [--log DIR]` runs the document, exiting 0 on success, 1 on run failure, and 2 on usage or schema/config error.
- The evidence is `tests/flow/test_plan_document.py`; `tests/flow/test_options.py`; `tests/runner/test_runner.py`.
- Where it fits: flow selection is external to the document, in (Start runs from a shell or pipeline) `CP-028`.
- Where it strains: how resolution works belongs to (Engine design) `INFO-011`, and the decision and its alternatives are (Run-options decision) `DR-017` (supersedes `DR-015`).
