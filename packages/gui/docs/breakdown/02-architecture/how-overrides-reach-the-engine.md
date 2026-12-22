---
id: INFO-031
type: info
title: How overrides reach the engine
summary: GUI edits the plan document per occurrence; the engine owns matching and precedence rules
date: 2026-11-19
status: current
---

# How overrides reach the engine

## Purpose

The reader tracing a GUI edit into the engine uses this leaf to see where the edit enters and where matching rules live; without it, the border is unclear.

---

The GUI edits the plan document, and the headless adapter carries each edit to the engine as a `flow-plan/3` document (`lazy_root(..., plan=...)` creates the root handle and `construct(handle, plan=...)` builds the graph) and `FlowExecutor.override` semantics, whose matching and precedence rules belong to the engine, not the GUI.

- A node edit carries `path` and `instance`, so it targets one occurrence.
- Parameter, policy, and `auto_resolve` edits are overlaid through `FlowExecutor.override` (which accepts `auto_resolve=None` and validates it as true or false) on the graph; the graph is exported back to a `flow-plan/3` document and execution rebuilds from that document with `lazy_root(..., plan=...)` and `construct(..., plan=...)`.
- The document's `nodes[].policy` and `nodes[].auto_resolve` are applied by `FlowExecutor.override` / `lazy_root(..., plan=...)` / `construct(..., plan=...)` and the headless node override by node identity.
- Planning passes root parameters into fresh construction and never re-emits them as overrides. A root-only seed needs one `run_flow` call; the fresh-baseline override pass runs only for actual node edits, while stale-identity checks still compare every seed node.
- The GUI re-plans with the edit and compares the two documents before the run; `resolve_flow` applies overrides once and re-locates the target after them.
- The engine's precedence applies: a plan policy value beats a step's own declared policy, while an explicit code binding or policy value wins; a read-only parameter or changed explicit code binding is refused or skipped with its reason.
- An `auto_resolve` toggle and parameter or policy edits are keyed by node identity, so automatic synchronization re-applies them to the same occurrence. An identity absent from the fresh plan, or a seed node with no identity, is skipped with a warning for that occurrence and never applied name-wide. The warning tells the user to select and edit a current occurrence after automatic synchronization.
