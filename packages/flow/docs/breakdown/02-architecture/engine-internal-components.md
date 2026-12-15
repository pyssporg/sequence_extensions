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
| `_graph.py` | `FlowGraph`, `FlowNode`, graph value, identity lookup, policy resolution, invalidation, blocked/children, pruning |
| `_params.py` | Parameter specs, root specs, call layout, and declared `@node` policy extraction |
| `_executor.py` | `FlowExecutor` operations, `Run`, run lifecycle, cancellation watcher, run-log lifecycle, plan load/export bridge |
| `_config` | Internal `UNSET`, defaults and validation/signature helpers, `RunContext`, execution `ContextVar`, frame and execution scopes |
| `_planning` | `flow-plan/3` document build/validate/load/decode/write (`document.py`), strict plan binding and validation (`binding.py`), and schema builder (`schema.py`) |
| `_execution/node.py` | `@node`, `NodeFunction`, `.submit()` |
| `_execution/gather.py` | gather container planning/fill and shape preservation |
| `_execution/pass_engine.py` | `_Pass`: one resolve/run pass's `GraphFuture` per node, policy resolution, process header, attempt callbacks, returned-future settlement, cancellation |
| `_execution/attempt.py` | Attempt state, body execution, deadlock guard, and shared attempt-record assembly |
| `_execution/direct.py` | Direct plain-call node execution in the caller thread with attempt logging |
| `_execution/finalize.py` | Run finalization, pending-attempt finalization, ordered records, and failed-node paths |
| `_execution/process.py` | Process child entry, record buffer, `_ChildResult`/`_ChildFailure` transport, child-side record draft |
| `_execution/pickle.py` | Node-function pickle transport and per-module alias |
| `_execution/cancellation.py` | Dependency-cause derivation on future chains |
| `_recording` | `RunLog` writer/reader (`runlog.py`), record constructors (`records.py`), attempt-record assembly (`attempts.py`), serialization (`serialize.py`) with strict JSON and fixed-clock reference mode |
| `schemas/` | Checked-in normative `flow-plan/3` JSON Schema |

`_execution/node.py` and `_graph.py` share submission through the active `RunContext`; `_execution/pass_engine.py` builds a `GraphFuture` per node occurrence with the resolved policy and process flag, passes the generic guard hook, and collects attempt records from `on_attempt` (or process child replay); `_executor.py` owns the run lifecycle around the pass. `_recording` stays free of execution imports except the `GraphFuture` type in serialization. The plan document and schema are the contract owned by (Flow-plan/3 is the wire contract) `INFO-049`.
