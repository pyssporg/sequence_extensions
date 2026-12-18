---
id: INFO-011
type: info
title: Flow engine — graph value, executor service, and the run log
summary: Seven public names split a mutable FlowGraph from a FlowExecutor service over the futures library; run writes the executed truth
date: 2026-12-10
status: current
---

# Flow engine — graph value, executor service, and the run log

## Purpose

The engineer changing the flow engine uses this node to locate the public seven-name split between graph value, executor service, and run; without it, graph state and execution responsibilities blur across the layer.

---

The flow layer (`sequence_extensions.flow`) is the audit-first engine on the
futures library. Its public surface is exactly seven names: `@node`, `gather`,
`FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, and `RunLog`. The split of
graph from executor is owned by the flow layer; `futures.RecursiveFuture` and
`RecursivePool` stay a separate low-level package.

The public members of each type and the executor operations are (Flow public
members and executor operations) `INFO-061`. Policy and executor parameters are
(Flow policy and parameters) `INFO-058`; run semantics, log record kinds, and
limits are (Flow run semantics and the run log) `INFO-059` and (Flow run-log
reading and accepted limits) `INFO-062`; the node-body future contract is
(Node body and future consumption) `INFO-015`; the plan contract is (Flow-plan/3
is the wire contract) `INFO-049`.

This layer excludes the futures library, `futures.RecursiveFuture`, `RecursivePool`,
and `mechanics`, and the use-case catalog. The public split and execution model
are owned here.
