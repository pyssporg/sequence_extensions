---
id: INFO-049
type: info
title: Flow-plan/2 is the wire contract
summary: Engine owns the flow-plan/2 schema; the plan document is the only artifact that crosses the engine's library border
date: 2026-11-19
status: current
---

# Flow-plan/2 is the wire contract

The engine owns the `flow-plan/2` schema; the plan document is the only artifact that crosses the engine's library border.

- **Owner:** the engine ships the normative schema at `packages/flow/src/sequence_extensions/schemas/flow-plan-2.schema.json` and exposes `flow.plan_schema()`.
- **Library border:** the plan document is the only artifact that crosses; consumers outside the engine validate it against the published schema, and code crosses only through the engine's public symbols. The layer order and the one-way rule live in [Architecture](/docs/architecture.md).
- **No mirror:** the schema is the single definition of the document model; no consumer re-declares it.
