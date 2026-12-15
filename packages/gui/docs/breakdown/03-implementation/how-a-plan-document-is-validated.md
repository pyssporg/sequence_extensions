---
id: INFO-048
type: info
title: How a plan document is validated
summary: schema.py loads the installed engine artifact, caches a draft 2020-12 validator, reports capped path errors
date: 2026-11-19
status: current
---

# How a plan document is validated

`schema.py` validates every `flow-plan/3` document against the engine schema shipped in the installed package; the GUI keeps no pydantic mirror of the plan.

- **Load:** `importlib.resources` reads `sequence_extensions/schemas/flow-plan-3.schema.json` from the installed engine once per process; a missing artifact fails with an install hint.
- **Contract:** the schema is the only document model that crosses between packages, so the GUI never re-declares it (`INFO-049`).
- **Validate:** one cached `Draft202012Validator`; `validate_plan` raises `PlanValidationError` with errors sorted by JSON path and capped at five.
- **Partial seeds:** `is_complete_document` checks the schema's required keys for the document, nodes, policy, parameters, and edges; an incomplete seed is validated only after the engine re-plans it.
- **Forms and defaults:** `param_form`, `policy_form`, and `policy_defaults` derive field names, types, minima, nullability, and defaults from the artifact's `$defs/param` and `$defs/policy`; the browser policy editor reads them from `/api/schema`.
- **Annotations:** `editable` and `note` are GUI-only dict keys; `to_document()` strips them before export or execution (`INFO-033`), leaving engine fields such as `read_only`, `reason`, and `auto_resolve` intact.
