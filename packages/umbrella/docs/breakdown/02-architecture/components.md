---
id: INFO-003
type: info
title: Components
summary: Cross-package decomposition of the five import packages — responsibilities, stable interfaces, and data flow; engine internals live in the package breakdowns
date: 2026-12-22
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
| `futures` | Graphs, outcomes, returned work, parameters, policy, process attempts |
| `flow` | Audited run layer: plan, policy provenance, log, identity, occurrence metadata |
| `flow_runner` | The headless run API and `flow-runner` CLI over `flow` |
| `seq_ext_gui` | The optional local web GUI, isolated in subprocesses |
| `sequence_extensions` | The umbrella root facade: one install and one import root |

The stable interfaces are `list_ext`, `dict_ext`, `gen_ext`, and `KeyValueTuple` for `ext`; the three public surfaces (`RecursiveFuture`, `RecursiveGraph`, `RecursivePool`), value types (`AttemptPolicy`, `Evaluation`, `GraphShape`, `Edge`, `FailureOrigin`), graph helpers (`iter_postorder`, `dependency_graph`, `validate`, `snapshot`), and errors (`CycleError`, `BusyStepError`, `UnavailableInputError`) for `futures`, with the umbrella re-exporting only `RecursiveFuture`, `RecursivePool`, and `AttemptPolicy`; the six `sequence_extensions.flow` public names (`node`, `gather`, `FlowGraph`, `FlowExecutor`, `Run`, `RunLog`) for `flow`; `run_flow`, `resolve_flow`, `HeadlessRun`, `HeadlessInspection`, their helpers, and the CLI for `flow_runner`; and the engine headless API plus only the current `flow-plan/4` JSON Schema for the GUI. Futures owns the future and graph state: scheduling, dependency and runtime returned-work resolution, outcomes and failure origins, graph shape, raw arguments, attempt policy rules/defaults and execution, policy override, exact step/evaluation cancellation, and downstream invalidation. Its cancellation follows the canonical policy (`packages/futures/docs/breakdown/02-architecture/uniform-cancellation-policy.md:18`). Flow owns occurrence registry and identity, the construction-only returned occurrence map for raw direct expansion, resolved invocation propagation for plans and read-only/settable rules, plan baselines, sparse policy layers and provenance, `auto_resolve`, gather shape reconstruction, audit enrichment, in-body parent identity, returned-work aggregate duration, run log, process envelope and replay, `save_payloads`, and run cancellation acceptance, verdict, and same-graph rerun exclusion. Flow delegates owned evaluation cancellation to futures without occurrence fan-out and observes futures state to assemble audit records; it does not keep a second source of truth.

`flow` reaches futures only through the public futures surface listed above, never `_internal` or private methods.

## Data flow

A decorated function is the root node; it calls or submits other nodes, and futures passed as arguments become dependency edges. `FlowGraph` holds the mutable graph, and `FlowExecutor` constructs it, resolves the `auto_resolve` frontier with no run log, applies overrides and resets, exports a plan, and runs it on its pool. A run evaluates returned/argument/gather-reachable nodes and returns one `Run`: the root value in `Run.result` and one JSON-lines log.

Current export is only `flow-plan/4`, an override-and-exploration document crossing engine, runner, and GUI. Root inputs, exact-identity explicit parameter/policy/`auto_resolve` overrides, and explored returned relationships are authoritative. Cached nodes, edges, effective values, `read_only`, and `reason` are display data only; the document has no outcomes or provisional values. Strict display restore reproduces saved intent and exploration with zero body calls and remains unvalidated. Before Resolve, Execute, or permitted expansion, current code recomposes necessary composition and applies explicit overrides with code-wins. Manual Resolve executes only required prerequisites without a log; Execute recomposes everything fresh with a complete log. Other markers fail as unsupported. Engine owns fields, values, identity, and stale-code diagnostics (`packages/flow/docs/breakdown/02-architecture/flow-plan-4-is-the-wire-contract.md:18`), and the GUI consumes the runner contract (`packages/gui/docs/breakdown/02-architecture/how-overrides-reach-the-engine.md:18`).

Each package owns its exact symbols, file map, and internals in its own breakdown; this node owns only what crosses a boundary. The flow execution model lives in the flow package's architecture layer; the flow planning contract is owned by the flow package. Scope is `INFO-001`.
