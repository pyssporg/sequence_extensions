---
id: INFO-002
type: info
title: Deliverables
summary: What sequence_extensions ships — six distributions, their import roots, one-line responsibilities, and explicit out-of-scope items
date: 2026-11-13
status: current
---

# Deliverables

## Purpose

The reader deciding whether the workspace delivers a needed capability uses this node to see the six distributions and what each one is for; without it, package purpose and product scope are scattered across five breakdowns.

---

`sequence_extensions` is a Python library (>= 3.11, no runtime dependencies) shipped as six distributions under `packages/`: `ext`, `futures`, `flow`, `runner`, `gui`, and the umbrella `sequence-extensions-flow`. `ext` and `futures` re-export from the package root; `flow` and `flow_runner` are imported as their own packages. The reader-facing map is the [repository README](/README.md).

The umbrella exists for one install and one import root over the packages it ships; the split between them is an internal concern ([architecture](/docs/architecture.md)).

## What ships

| Distribution | What it delivers |
| --- | --- |
| `ext` | Functional helpers for built-in sequences |
| `futures` | The futures library: dependency graphs, a bounded pool, and a bounded child-process attempt |
| `flow` | The flow engine: parallel, deterministic, and audited (`INFO-011`) |
| `flow_runner` | The headless run API and `flow-runner` CLI over `flow` (`INFO-003`) |
| `seq_ext_gui` | Optional local web GUI behind the `gui` extra; imports only the public API |
| `sequence_extensions` | Umbrella facade: four engine dependencies, the `dev`/`gui` extras |

The exact public surface of each package is its own breakdown reference and `__all__`; this node owns only what is delivered.

Out of scope: git-based change management inside model archives, STMD/SRMD traceability metadata beyond the run-log record, FMI/SSP model packaging, distributed execution beyond recipes, and replay by re-execution. Scope boundaries are `INFO-001`; the flow engine internals are `INFO-011`.
