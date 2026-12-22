---
id: INFO-049
type: info
title: Flow-plan/3 is the wire contract
summary: Engine owns the flow-plan/3 graph document schema; the plan document is the portable artifact crossing the engine's library border
date: 2026-12-21
status: current
---

# Flow-plan/3 is the wire contract

## Purpose

The engine maintainer or integration consumer uses this node to know the flow-plan/3 document is the portable graph artifact crossing the library border; without it, consumers re-declare the schema.

---

The engine owns the `flow-plan/3` schema; the plan document is the portable
graph artifact crossing the engine's library border.

The document carries `schema: "flow-plan/3"`, root input values in `parameters`,
per-node entries (`id`, `name`, `kind`, `path`, `instance`, `auto_resolve`,
`policy`, `params`), and `edges`; a gather entry carries `kind: "gather"` and
empty `params`, with one edge per dependency. The per-node `policy` object carries the retry,
pause, and time-limit settings and the optional boolean `save_payloads` (default
`false`), which export includes; existing required policy fields are unchanged.
No executor setting is carried; plan comparison is external. Per-node `value` fields are optional: the inspection
export omits them, while `values=True` keeps them. Root input values remain in
the document so a saved inspection plan can be loaded. Parameter entries carry
type, required flag, default, optional read-only flag/reason, and optional
value; dependency-supplied values are not settable.

The engine ships the normative schema at
`packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json:1`. The
generator is `_internal.planning.schema.PlanSchema.plan_schema` (also exposed as
the module alias `plan_schema`), internal so the public surface stays six names. `FlowExecutor.export_plan()` produces the document;
`FlowExecutor.lazy_root(node, plan=...)` creates a detached root handle with root inputs bound from the document, and
`FlowExecutor.construct(handle, plan=...)` validates it strictly, rejects unknown
inputs/nodes/settings, and loads the graph. The layer order and one-way rule
live in the repository architecture document.

The schema is the single published definition of the document model; no
consumer re-declares it. `PlanDocument.validate_plan_document` is the
zero-dependency runtime validator: it uses the same key constants from
`schema.py` and adds strict type and cross-field checks that JSON Schema cannot
enforce.
