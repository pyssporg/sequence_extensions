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

The engineer changing the flow engine uses this node to see which private subpackage owns each
concern; without it, changes land in the wrong seam and duplicate responsibilities.

---

- The flow package is one public `__init__` over the private `_internal` subpackage plus the packaged schema; `packages/flow/src/sequence_extensions/flow/_internal/graph.py:128` owns `FlowNode`, `FlowGraph`, `GraphNodes`, graph value, identity lookup, policy resolution, invalidation, blocked_frontier/dependents, pruning, and the pool-completion-aware `FlowNode.result`.
- `packages/flow/src/sequence_extensions/flow/_internal/params.py:11` owns `ParamSpec` and `Params` (parameter specs, root specs, call layout, and declared `@node` policy extraction).
- `packages/flow/src/sequence_extensions/flow/_internal/executor.py:60` owns `FlowExecutor` operations (including `_validated_policy_mapping`), `Run`, run lifecycle, cancellation watcher, run-log lifecycle, the plan load/export bridge, and declared-graph cycle validation through public `RecursiveFuture.validate` at the end of `construct` and on entry to `resolve`/`run` (`CycleError` before execution); it drives each pass through `RecursivePool.submit` completion futures and finalizes the root's actual final value into `Run.result`.
- `packages/flow/src/sequence_extensions/flow/_internal/config` owns internal `Unset`/`OptionChecks`, defaults and validation/signature helpers, `FlowContext`, execution `ContextVar`, and `Context` frame/execution scopes.
- `packages/flow/src/sequence_extensions/flow/_internal/planning` owns `PlanDocument` (`document.py`), `PlanBinding` (`binding.py`), and `PlanSchema` (`schema.py`) for `flow-plan/3` document build/validate/load/decode/write, strict plan binding and validation, and the schema builder.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:12` owns `NodeFunction` (`node` alias) and `.submit()`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/gather.py:33` owns `Gather` (`gather` alias) and `Slot` for gather container planning/fill and shape preservation.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:34` owns `Pass`: one resolve/run pass's `RecursiveFuture` per node, its pool-resolved completion future from `RecursivePool.submit` (`completions`, `submit`, `completion_for`), policy resolution, process header, attempt callbacks, returned-work timeout observed on the completion, and cancellation of the node future, returned futures, and completion.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:18` owns `AttemptState`, `AttemptExecution`, and `AttemptRecords`: attempt state, body execution, deadlock guard, and shared attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/direct.py:13` owns `Direct` for direct plain-call node execution in the caller thread with attempt logging, calling public `RecursiveFuture.execute()` and `.result()` and resolving returned `RecursiveFuture`/plain `Future` chains inline to their final value (a cyclic chain raises `RuntimeError`).
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:17` owns `Finalize`: completion-based run finalization, pending-attempt finalization, ordered records, failed-node paths, and FlowNode/gather/final_errors dependency-cause resolution in `Finalize.dependency_error_for_node` from each node's pool-resolved completion future, reading a returned future's chain cause from public `RecursiveFuture.cancellation_cause()`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:62` owns `ProcessChild` (`run_child_attempt` alias): process child entry, record buffer, `ChildResult`/`ChildFailure` transport, and child-side record draft.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pickle.py:16` owns `NodePickling` for node-function pickle transport and per-module alias.
- `packages/flow/src/sequence_extensions/flow/_internal/recording` owns `RunLog` writer/reader (`runlog.py`), `Records` record constructors (`records.py`), `AttemptRecording` attempt-record assembly (`attempts.py`), and `Serialize` serialization (`serialize.py`) with strict JSON and fixed-clock reference mode.
- `packages/flow/src/sequence_extensions/schemas` owns the checked-in normative `flow-plan/3` JSON Schema.

The node and graph modules share submission through `FlowContext`; the pass engine builds a `RecursiveFuture`
per node occurrence with resolved policy and process flag, submits it through `RecursivePool.submit`, and keeps
the returned pool-resolved completion future (distinct from `RecursiveFuture.future`, which holds exactly the
body result); it passes the generic guard hook and collects attempt records from `on_attempt` (or process
child replay); the executor owns the run lifecycle around the pass. Flow reaches the graph substrate
through public `RecursiveFuture` seams — `validate`, `execute()`/`result()`, `settle_exception()`, and
`cancellation_cause()` — and `RecursivePool.submit`'s completion future, with no private futures module
import. Recording stays free of execution imports except the `RecursiveFuture` type in serialization; the
plan document and schema are the contract owned by (Flow-plan/3 is the wire contract) `INFO-049`.
