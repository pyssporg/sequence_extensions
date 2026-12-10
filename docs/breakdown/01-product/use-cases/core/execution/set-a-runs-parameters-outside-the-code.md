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

**The observable outcome** is that one plan document carries the run settings
and the root inputs with values, with omitted settings keeping concrete
defaults, and it launches the run without a code change.

1. One plan document carries the run settings — concurrency limit, summary
   mode, reference clock, and run-level retries, backoff, and timeout — and the
   root inputs with values; omitted settings keep concrete defaults.
2. A plan's step policy beats policy written in code, while explicit values in
   code keep winning and the built-in default fills the rest.
3. The document starts the run with no process-wide configuration and no
   import-order constraint.
4. An unknown input, step, or setting is rejected before execution, naming what
   the run cannot use.
5. The document does not choose which flow to run; that selection stays outside
   it, and a value the flow binds explicitly cannot be overridden.

**The evidence** is `tests/flow/test_plan_document.py`;
`tests/flow/test_options.py`; `tests/runner/test_runner.py`.

**Where it fits.** The plan's shape, per-step policy, and root input surface are
(See a flow before it runs) `CP-031`, and the settable-input list is (Extract
what a flow can be tuned with) `CP-032`. Flow selection is external to the
document, in (Start runs from a shell or pipeline) `CP-028`. The decision and
its alternatives are (Run-options decision) `DR-017` (supersedes `DR-015`).

**Where it strains.** The document does not choose which flow to run, and it
cannot override a value the flow binds explicitly.
