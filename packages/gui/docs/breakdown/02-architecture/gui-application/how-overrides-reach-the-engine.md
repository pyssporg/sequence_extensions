---
id: INFO-031
type: info
title: How overrides reach the engine
summary: GUI edits the plan document per occurrence; engine semantics live in CP-033 and CP-034
date: 2026-11-19
status: current
---

# How overrides reach the engine

## Purpose

The reader tracing a GUI edit into the engine uses this leaf to see where the edit enters and where matching rules live; without it, the border is unclear.

---

The GUI edits the plan document, and `apply_override` carries each edit to the engine, whose matching and precedence rules live in the capability leaves.

- A node edit carries `path` and `instance`, so it targets one occurrence.
- `apply_override` writes the value into the plan document, and `execute_plan` rebuilds the node registry from it.
- The document's `nodes[].policy` reaches the engine as `RunOptions.node_policies`.
- The GUI re-plans with the edit and compares the two documents before the run (`CP-034`).
- Identity or name matching, and code binding beating a document value, follow `CP-033`.
- An identity absent from the fresh plan, or a seed node with no identity, is skipped with a warning for that occurrence; the edit is never applied name-wide (`CP-033`).
