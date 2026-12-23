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

The GUI edits authoritative root inputs, exact-identity overrides, and exploration in the real `flow-plan/4` document, then passes that complete document to the runner. Cached nodes, edges, `read_only`, `reason`, and effective values are view data only.

- Root-input edits update `parameters`. Every non-root parameter, policy, and `auto_resolve` edit upserts one exact-identity `overrides` entry; partial policies and dormant overrides survive.
- `root_inputs` is only a transient fresh-construction form before the first valid plan. Strict `expand_auto=False` returns saved exploration with zero bodies and remains unvalidated. Ordinary selection and import synchronize with `expand_auto=true`.
- Before Resolve, Execute, or automatic expansion, current code and explicit overrides are synchronized. Root false gives root-only fresh planning; effective-auto occurrences alone expand permitted work.
- Cached editability and effective values never decide override authority. Explicit code-bound overrides fail safely during synchronization, and exact independent overrides ignore unrelated equal values.
- Execution calls `run_flow` directly and applies actual synchronized post-run structure for success or failure. History replay does not replace the active plan.
- Older plan versions are rejected as unsupported before planning, Resolve, Execute, or import.
