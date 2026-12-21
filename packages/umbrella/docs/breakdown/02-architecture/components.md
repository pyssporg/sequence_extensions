---
id: INFO-003
type: info
title: Components
summary: Cross-package decomposition of the five import packages — responsibilities, stable interfaces, and data flow; engine internals live in the package breakdowns
date: 2026-12-21
status: current
---

# Components

## Purpose

The engineer placing a change in the right package uses this node to see the cross-package decomposition and the interfaces that cross a boundary; without it, a change lands in the wrong distribution or crosses a package boundary silently.

---

The workspace decomposes into five import packages — `ext`, `futures`, `flow`, `flow_runner`, and `seq_ext_gui` — plus the umbrella `sequence_extensions` facade. This node owns what each package is responsible for, the stable interfaces at the boundaries, and the data flow between them. The layer order and the one-way dependency rule are owned by the repository architecture document, not restated here.

| Package | Responsibility |
| --- | --- |
| `ext` | Functional helpers over `list`, `dict`, and generators |
| `futures` | Dependency graphs, bounded evaluation, override, invalidation, process attempts |
| `flow` | Run layer: policy precedence, log, planning, process envelope, occurrence metadata |
| `flow_runner` | The headless run API and `flow-runner` CLI over `flow` |
| `seq_ext_gui` | The optional local web GUI, isolated in subprocesses |
| `sequence_extensions` | The umbrella root facade: one install and one import root |

The stable interfaces are `list_ext`, `dict_ext`, `gen_ext`, and `KeyValueTuple` for `ext`; the three public surfaces (`RecursiveFuture`, `RecursiveGraph`, `RecursivePool`), value types (`AttemptPolicy`, `Evaluation`, `GraphShape`, `Edge`, `FailureOrigin`), graph helpers (`iter_postorder`, `dependency_graph`, `validate`, `snapshot`), and errors (`CycleError`, `BusyStepError`, `UnavailableInputError`) for `futures`, with the umbrella re-exporting only `RecursiveFuture`, `RecursivePool`, and `AttemptPolicy`; the six `sequence_extensions.flow` public names (`node`, `gather`, `FlowGraph`, `FlowExecutor`, `Run`, `RunLog`) for `flow`; `run_flow`, `resolve_flow`, `HeadlessRun`, `HeadlessInspection`, their helpers, and the CLI for `flow_runner`; and the engine headless API plus the `flow-plan/3` JSON Schema for the GUI. Futures owns graph scheduling, dependency and returned-work resolution, policy override, and downstream invalidation; flow owns audit, policy precedence, plan, run log, identity, process envelope, and occurrence metadata.

`flow` imports only the public futures names `RecursiveFuture`, `RecursivePool`, and `validate`, never `_internal` or private methods.

## Data flow

A decorated function is the root node; it calls or submits other nodes, and futures passed as arguments become dependency edges. `FlowGraph` holds the mutable graph, and `FlowExecutor` constructs it, resolves the `auto_resolve` frontier with no run log, applies overrides and resets, exports a plan, and runs it on its pool. A run evaluates returned/argument/gather-reachable nodes and returns one `Run`: the root value in `Run.result` and one JSON-lines log. A `flow-plan/3` document supplies root input values, per-node parameters and policy, `auto_resolve`, and edges, with no executor setting; the root node is selected outside it.

Each package owns its exact symbols, file map, and internals in its own breakdown; this node owns only what crosses a boundary. The flow execution model lives in the flow package's architecture layer; the flow planning contract is owned by the flow package. Scope is `INFO-001`.
