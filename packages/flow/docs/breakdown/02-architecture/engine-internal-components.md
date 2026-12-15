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

The flow package is one public `__init__` over private modules plus the packaged schema. `packages/flow/src/sequence_extensions/flow/_graph.py` holds the `FlowGraph`/`FlowNode` value; `packages/flow/src/sequence_extensions/flow/_executor.py` holds `FlowExecutor`, `Run`, and execution orchestration over `GraphFuture`.

- `packages/flow/src/sequence_extensions/flow/_graph.py` owns `FlowGraph`, `FlowNode`, graph value, identity lookup, policy resolution, invalidation, blocked/children, and pruning.
- `packages/flow/src/sequence_extensions/flow/_params.py` owns parameter specs, root specs, call layout, and declared `@node` policy extraction.
- `packages/flow/src/sequence_extensions/flow/_executor.py` owns `FlowExecutor` operations, `Run`, run lifecycle, cancellation watcher, run-log lifecycle, and the plan load/export bridge.
- `packages/flow/src/sequence_extensions/flow/_config` owns internal `UNSET`, defaults and validation/signature helpers, `RunContext`, execution `ContextVar`, frame and execution scopes.
- `packages/flow/src/sequence_extensions/flow/_planning` owns `flow-plan/3` document build/validate/load/decode/write (`document.py`), strict plan binding and validation (`binding.py`), and the schema builder (`schema.py`).
- `packages/flow/src/sequence_extensions/flow/_execution/node.py` owns `@node`, `NodeFunction`, and `.submit()`.
- `packages/flow/src/sequence_extensions/flow/_execution/gather.py` owns gather container planning/fill and shape preservation.
- `packages/flow/src/sequence_extensions/flow/_execution/pass_engine.py` owns `_Pass`: one resolve/run pass's `GraphFuture` per node, policy resolution, process header, attempt callbacks, returned-future settlement, and cancellation.
- `packages/flow/src/sequence_extensions/flow/_execution/attempt.py` owns attempt state, body execution, deadlock guard, and shared attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_execution/direct.py` owns direct plain-call node execution in the caller thread with attempt logging.
- `packages/flow/src/sequence_extensions/flow/_execution/finalize.py` owns run finalization, pending-attempt finalization, ordered records, and failed-node paths.
- `packages/flow/src/sequence_extensions/flow/_execution/process.py` owns process child entry, record buffer, `_ChildResult`/`_ChildFailure` transport, and child-side record draft.
- `packages/flow/src/sequence_extensions/flow/_execution/pickle.py` owns node-function pickle transport and per-module alias.
- `packages/flow/src/sequence_extensions/flow/_execution/cancellation.py` owns dependency-cause derivation on future chains.
- `packages/flow/src/sequence_extensions/flow/_recording` owns `RunLog` writer/reader (`runlog.py`), record constructors (`records.py`), attempt-record assembly (`attempts.py`), serialization (`serialize.py`) with strict JSON and fixed-clock reference mode.
- `packages/flow/src/sequence_extensions/schemas` owns the checked-in normative `flow-plan/3` JSON Schema.

`packages/flow/src/sequence_extensions/flow/_execution/node.py` and
`packages/flow/src/sequence_extensions/flow/_graph.py` share submission through
the active `RunContext`;
`packages/flow/src/sequence_extensions/flow/_execution/pass_engine.py` builds a
`GraphFuture` per node occurrence with the resolved policy and process flag,
passes the generic guard hook, and collects attempt records from `on_attempt`
(or process child replay);
`packages/flow/src/sequence_extensions/flow/_executor.py` owns the run lifecycle
around the pass. `packages/flow/src/sequence_extensions/flow/_recording` stays
free of execution imports except the `GraphFuture` type in serialization. The
plan document and schema are the contract owned by (Flow-plan/3 is the wire
contract) `INFO-049`.
