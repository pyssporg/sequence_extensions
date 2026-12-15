---
id: INFO-003
type: info
title: Components
summary: Cross-package decomposition of the five import packages — responsibilities, stable interfaces, and data flow; the layer order and one-way rule live in docs/architecture.md; engine internals live in the package breakdowns
date: 2026-11-13
status: current
---

# Components

## Purpose

The engineer placing a change in the right package uses this node to see the cross-package decomposition and the interfaces that cross a boundary; without it, a change lands in the wrong distribution or a package boundary is crossed silently. The layer order and the one-way dependency rule are owned by [`docs/architecture.md`](/docs/architecture.md), not restated here.

---

The workspace decomposes into five import packages — `ext`, `futures`, `flow`, `flow_runner`, and `seq_ext_gui` — plus the umbrella `sequence_extensions` facade. This node owns what each package is responsible for, the stable interfaces at the boundaries, and the data flow between them.

| Package | Responsibility |
| --- | --- |
| `ext` | Functional helpers over `list`, `dict`, and generators |
| `futures` | The futures library: dependency graphs, a bounded pool, and a bounded child-process attempt |
| `flow` | The audit-first engine: policy, run boundary, run log, planning |
| `flow_runner` | The headless run API and `flow-runner` CLI over `flow` |
| `seq_ext_gui` | The optional local web GUI, isolated in subprocesses |
| `sequence_extensions` | The umbrella root facade: one install and one import root |

The stable interfaces are `list_ext`, `dict_ext`, `gen_ext`, and `KeyValueTuple` for `ext`; `GraphFuture`, `GraphPool`, and `ProcessFuture` for `futures`; the `sequence_extensions.flow` public symbols for `flow`; `run_flow` and the CLI for `flow_runner`; and the engine headless API plus `flow-plan/2` for the GUI.

## Data flow

A decorated function is the root node; it calls or submits other nodes, and futures passed as arguments become dependency edges. The pool binds and schedules the reachable graph, and results flow along the edges. A run drains every submitted node and returns one `Run`: the root value in `Run.result` and one JSON-lines log. A `flow-plan/2` document supplies root values, node parameters and policy, and run options; the root node is selected outside it.

Each package owns its exact symbols, file map, and internals in its own breakdown; this node owns only what crosses a boundary. The flow execution model is `INFO-011`; the flow planning contract is `INFO-049`. Scope is `INFO-001`.
