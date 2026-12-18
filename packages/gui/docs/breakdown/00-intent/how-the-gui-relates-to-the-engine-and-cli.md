---
id: INFO-028
type: info
title: How the GUI relates to the engine and CLI
summary: Same engine API as the CLI; the CLI stays the batch path
date: 2026-11-12
status: current
---

# How the GUI relates to the engine and CLI

## Purpose

The reader placing the GUI beside the batch path uses this leaf to see they share one engine and one plan; without it, the GUI looks like a second engine.

---

- The GUI and the CLI both call the engine's headless run API (`run_flow`, `resolve_flow`); the GUI adds plan-edit detection and its own wire policy, and copies no engine logic.
- Both paths read one flow module and one `flow-plan/3` JSON plan.
- `flow-runner PLAN.json --module MODULE [--flow NAME]` runs a prepared plan as the batch path, with no preview or edit step.
- The GUI adds graph preview, selective node resolution, plan import/export, per-run plan edits, and a run log that streams while the run runs.
- Every GUI discover, evaluate, resolve, or execute runs in a fresh subprocess, and the web process never imports flow code.
- A value the flow binds explicitly stays read-only, so the GUI cannot override code.
