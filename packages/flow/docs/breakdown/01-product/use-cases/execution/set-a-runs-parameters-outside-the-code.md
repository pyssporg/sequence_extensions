---
id: CP-026
type: capability
title: Set a flow's parameters outside the code
summary: Root input values and per-step policy live in one plan document; explicit values in code keep winning, plan policy overrides policy written in code, and the document starts the run without a code edit
date: 2026-10-16
status: current
---

# Set a flow's parameters outside the code

## Purpose

The operator tuning tonight's campaign without a Python edit uses this
capability to set root inputs and per-step policy in one document; without it,
every change requires a code edit and a redeploy.

---

Root input values and per-step policy live in one plan document that starts the
run without a code change, while explicit values keep winning and plan policy
overrides policy written in code. Execution settings — pool, worker count, log
location, summary, and reference clock — stay on the executor in code.

**The request** is "tune retries, backoff, timeout, and the root's inputs for
tonight's campaign without editing Python."

**The goal** is to keep explicit values in code winning while a plan's
per-step policy is the supported override.

**The observable outcome** is that one plan document carries the root inputs
with values and each step's concrete retry, backoff, and timeout policy — no
run-level policy and no executor settings — and it starts the run without a code
change.

1. One plan document carries the root inputs with values and per-step policy as
   three concrete fields; it carries no run-level policy, and executor settings
   stay on the executor.
2. A plan's step policy beats policy written in code, while explicit values in
   code keep winning and the built-in default fills the rest.
3. The document starts the run with no process-wide configuration and no
   import-order constraint.
4. An unknown input, step, or setting is rejected before execution, naming what
   the run cannot use.
5. The document does not choose which flow to run and does not carry executor
   settings — pool, worker count, log, summary, or reference clock; both stay
   in code, and a value the flow binds explicitly cannot be overridden.

**The evidence** is `packages/flow/tests/test_plan_document.py`;
`packages/flow/tests/test_options.py`; `packages/runner/tests/test_runner.py`.

**Where it fits.** The plan's shape and per-step policy are (See a flow before it runs) `CP-031`, and its root input surface is (See the settable inputs of a flow before a run) `CP-086`. Flow selection is external to the document, in the runner package's shell entry point. The run-options decision and its alternatives are recorded in the product-wide decision archive.

**Where it strains.** The document does not choose which flow to run, does not
carry executor settings, and cannot override a value the flow binds explicitly.
