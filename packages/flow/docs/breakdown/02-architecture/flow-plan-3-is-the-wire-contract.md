---
id: INFO-049
type: info
title: Flow-plan/3 is the wire contract
summary: Engine owns the flow-plan/3 graph document schema; the plan document is the portable artifact crossing the engine's library border
date: 2026-12-10
status: current
---

# Flow-plan/3 is the wire contract

The engine owns the `flow-plan/3` schema; the plan document is the portable
graph artifact crossing the engine's library border.

- **Document:** `schema: "flow-plan/3"`, root input values in `parameters`, per-node entries (`id`, `name`, `kind`, `path`, `instance`, `auto_resolve`, `policy`, `params`), and `edges`. No executor setting is carried; plan comparison is external.
- **Values:** per-node `value` fields are optional — the inspection export omits them, `values=True` keeps them. Root input values remain in the document so a saved inspection plan can be loaded. Parameter entries carry type, required flag, default, optional read-only flag/reason, and optional value; dependency-supplied values are not settable.
- **Owner:** the engine ships the normative schema at `packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json`. The generator is `_planning.schema.plan_schema`, internal so the public surface stays seven names.
- **Library border:** `FlowExecutor.export()` produces the document; `FlowExecutor.construct(..., plan=...)` validates it strictly, rejects unknown inputs/nodes/settings, and loads the graph. The layer order and one-way rule live in [Architecture](/docs/architecture.md).
- **No mirror:** the schema is the single definition of the document model; no consumer re-declares it.
