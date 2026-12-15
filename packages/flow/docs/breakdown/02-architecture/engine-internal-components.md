---
id: INFO-054
type: info
title: Engine internal components
summary: Private subpackage map of sequence_extensions.flow — configuration, graph/executor, planning, execution helpers, recording, and the packaged plan schema
date: 2026-12-10
status: current
---

# Engine internal components

## Purpose

The engineer changing the flow engine uses this node to see which private subpackage owns each concern; without it, execution, planning, recording, and configuration changes land in the wrong seam and duplicate responsibilities.

---

The flow package is one public `__init__` over private modules plus the packaged schema. `_graph.py` holds the `FlowGraph`/`FlowNode` value; `_executor.py` holds `FlowExecutor`, `Run`, and execution orchestration over `GraphFuture`.

| Location | Owns |
| --- | --- |
| `_graph.py` | `FlowGraph`, `FlowNode`, parameter specs, policy resolution, invalidation, blocked/children, pruning |
| `_executor.py` | `FlowExecutor` operations, `Run`, graph execution on `GraphFuture`/`GraphPool`, attempt/log collection, cancellation, direct-call execution, plan load/export bridge |
| `_config` | Internal `UNSET`, validation/signature helpers, and the `ContextVar` (run, path, node, attempt, tokens, frame scope, worker markers) |
| `_planning` | `flow-plan/3` document build/validate/decode and schema builder |
| `_execution/node.py` | `@node`, `NodeFunction`, `.submit()` |
| `_execution/gather.py` | gather container planning/fill and shape preservation |
| `_execution/process.py` | Process child entry, attempt record draft transport, process-worker restrictions |
| `_execution/pickle.py` | Node-function pickle transport and per-module alias |
| `_execution/cancellation.py` | Dependency-cause derivation on future chains |
| `_recording` | `RunLog` writer/reader, records, serialization (`jsonable`, strict JSON), fixed-clock reference mode |
| `schemas/` | Checked-in normative `flow-plan/3` JSON Schema |

`_execution/node.py` and `_graph.py` share submission through the active `RunContext`; `_executor.py` builds a `GraphFuture` per node occurrence with the resolved policy and process flag, passes a generic guard hook, and collects attempt records from `on_attempt` (or process child replay). `_recording` stays free of execution imports except the `GraphFuture` type in serialization. The plan document and schema are the contract owned by (Flow-plan/3 is the wire contract) `INFO-049`.
