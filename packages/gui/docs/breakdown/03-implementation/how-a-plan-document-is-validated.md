---
id: INFO-048
type: info
title: How a plan document is validated
summary: schema.py loads the installed engine artifact, caches a draft 2020-12 validator, reports capped path errors
date: 2026-11-19
status: current
---

# How a plan document is validated

## Purpose

The reader checking plan validation uses this leaf to see how the GUI checks documents against the engine's published schema; without it, a local plan model could drift from the engine.

---

`schema.py` validates only current `flow-plan/4` structure against the engine's installed v4 artifact. Older markers receive a clear unsupported-version error. The GUI declares no document model.

- Each artifact loads through `importlib.resources` and is cached with `lru_cache`; a missing artifact raises an install hint.
- One cached `Draft202012Validator` serves the current artifact; `validate_plan` raises `PlanValidationError` with errors sorted by JSON path and capped at five.
- The v4 artifact rejects `frontier`, `supplied`, and `propagated`; older markers fail as unsupported before runner evaluation, and missing structure is never inferred.
- `param_form` and `policy_form` derive field metadata from the current artifact's `$defs/param` and `$defs/policy`; the browser policy editor reads them from `/api/schema`.
- Worker and browser documents remain lossless: no policy defaults, schema defaults, or value re-encoding are added. `to_engine_plan()` only deep-copies, and provisional snapshots remain outside `flow-plan/4` (What crosses the wire between API and worker) `INFO-033`.
