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

`schema.py` validates every `flow-plan/3` document against the engine schema shipped in the installed package; the GUI keeps no pydantic mirror of the plan.

- The load step uses `importlib.resources` to read the engine's `flow-plan-3.schema.json` resource from the `sequence_extensions.schemas` package once per process; a missing artifact fails with an install hint.
- The schema is the only document model that crosses between packages, so the GUI never re-declares it.
- Validation uses one cached `Draft202012Validator`; `validate_plan` raises `PlanValidationError` with errors sorted by JSON path and capped at five.
- `has_required_keys` checks the schema's required keys for the document, nodes, policy, parameters, and edges; an incomplete seed is validated only after the engine re-plans it.
- `param_form`, `policy_form`, and `policy_defaults` derive field names, types, minima, nullability, and defaults from the artifact's `$defs/param` and `$defs/policy`; the browser policy editor reads them from `/api/schema`.
- The plan is a pure engine `flow-plan/3` document; `paramDisplay` in the browser derives editability and notes from engine `read_only`/`reason`, provisional snapshots live in a separate inspection map, and the worker keeps the document intact (`to_engine_plan()` is a deep copy), leaving engine fields such as `read_only`, `reason`, and `auto_resolve` unchanged (What crosses the wire between API and worker) `INFO-033`.
