---
id: INFO-011
type: info
title: Flow engine — graph value, executor service, and the run log
summary: Six public names split a mutable FlowGraph from a FlowExecutor run layer over the futures graph substrate; run writes the executed truth
date: 2026-12-22
status: current
---

# Flow engine — graph value, executor service, and the run log

## Purpose

The engineer changing the flow engine uses this node to locate the public six-name split between graph value, executor service, and run; without it, graph state and execution responsibilities blur across the layer.

---

The flow layer (`sequence_extensions.flow`) is the audit-first run layer on the
futures library. Its public surface is exactly six names: `@node`, `gather`,
`FlowGraph`, `FlowExecutor`, `Run`, and `RunLog`; `FlowNode` is no longer
exported and lives as private occurrence metadata. The split of graph from
executor is owned by the flow layer; `futures.RecursiveFuture`, `RecursiveGraph`,
and `RecursivePool` are the graph substrate that owns future and graph state:
scheduling, dependency and runtime returned-work resolution, outcomes and failure origins,
graph shape, raw arguments, attempt rules/defaults and execution, policy override, uniform cancellation, and downstream invalidation. Flow adds occurrence registry and
identity, the construction-only returned occurrence map for raw direct expansion,
resolved invocation propagation for plans and read-only/settable rules, sparse policy
layers and provenance, `auto_resolve`, gather shape reconstruction, audit enrichment,
in-body parent identity, returned-work aggregate duration, log, process envelope and replay, `save_payloads`, and run cancellation acceptance, verdict, and rerun exclusion.

The public members of each type and the executor operations are (Flow public
members and executor operations) `INFO-061`. Policy and executor parameters are
(Flow policy and parameters) `INFO-058`; run semantics, log record kinds, and
limits are (Flow run semantics and the run log) `INFO-059` and (Flow run-log
reading and accepted limits) `INFO-062`; the node-body future contract is
(Node body and future consumption) `INFO-015`; the plan contract is (Flow-plan/3
is the wire contract) `INFO-049`.

This layer excludes the futures library and the use-case catalog. The public
split and execution model are owned here.
