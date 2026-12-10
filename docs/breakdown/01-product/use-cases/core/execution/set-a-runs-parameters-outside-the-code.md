---
id: CP-026
type: capability
title: Set a run's parameters outside the code
summary: Run options, per-step policy, and root inputs live in one plan document; explicit values keep winning, plan policy overrides policy written in code, and the document launches the run without a code change
date: 2026-10-16
status: current
---

# Set a run's parameters outside the code

## Purpose

The operator tuning tonight's campaign without a Python edit uses this
capability to set run options, root inputs, and per-step policy in one document;
without it, every change requires a code edit and a redeploy.

---

Run settings, per-step policy, and root inputs live in one plan document that
launches the run without a code change, while explicit values keep winning and
plan policy overrides policy written in code.

**The request** is "tune retries, timeout, concurrency limit, summary mode, and
the root's inputs for tonight's campaign without editing Python."

**The goal** is to keep explicit values in code winning while a plan's
per-step policy is the supported override.

**The observable outcome** is that one plan document carries the run settings,
the root inputs with values, and each step's effective policy and inputs, with
omitted settings keeping concrete defaults.

1. One plan document carries the run settings — concurrency limit, summary
   mode, reference clock, and run-level retries, backoff, and timeout — the root
   inputs with values, and each step's effective policy and inputs; omitted
   settings keep concrete defaults.
2. A plan's step policy beats policy written in code, while explicit values in
   code keep winning and the built-in default fills the rest.
3. The document starts the run with no process-wide configuration and no
   import-order constraint.
4. An unknown root input, step, step input, policy key, or setting key fails
   before execution, naming the offending key.
5. The document does not choose which flow to run; that selection stays outside
   it, and a value the flow binds explicitly cannot be overridden.

**The evidence** is `tests/flow/test_plan_document.py`;
`tests/flow/test_options.py`; `tests/runner/test_runner.py`.

**Where it fits.** Flow selection is external to the document, in
(Start runs from a shell or pipeline) `CP-028`. The decision and its
alternatives are (Run-options decision) `DR-017` (supersedes `DR-015`).

**Where it strains.** The document does not choose which flow to run, and it
cannot override a value the flow binds explicitly.
