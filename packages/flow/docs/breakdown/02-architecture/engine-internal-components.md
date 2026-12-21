---
id: INFO-054
type: info
title: Engine internal components
summary: Private subpackage map of sequence_extensions.flow — configuration, graph/executor, planning, execution helpers, recording, and the packaged plan schema
date: 2026-12-21
status: current
---

# Engine internal components

## Purpose

The engineer changing the flow engine uses this node to see which private subpackage owns each
concern; without it, changes land in the wrong seam and duplicate responsibilities.

---

- The package is one public `__init__` over the private `_internal` subpackage plus the packaged schema; `packages/flow/src/sequence_extensions/flow/_internal/graph.py:83` owns `FlowNode`, `FlowGraph`, and `GraphNodes`: graph value, identity, policy, invalidation, pruning, blocked_frontier/dependents, completion-aware `result`, and each occurrence's persistent `_future`/`_future_config` (initial future, active-pass hooks, future-state clearing on invalidation).
- `packages/flow/src/sequence_extensions/flow/_internal/params.py:12` owns `ParamSpec` and `Params`: parameter/root specs, call layout, `build_execution_call` (including gather template/dependency arguments), and declared policy extraction.
- `packages/flow/src/sequence_extensions/flow/_internal/executor.py:26` owns `FlowExecutor` operations, `Run`, construct, resolve/run dispatch through sessions, the plan load/export bridge, and declared-graph validation through public `validate` (`CycleError` before execution).
- `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:26` owns `OperationSession`, `ResolveSession`, and `RunSession`: per-operation context/pass setup, dependency-closure resolution in `resolve_one`, run-log lifecycle, cancellation watcher, completion-condition run loop, finalization, verdict, and clearing persistent future state at run start.
- `packages/flow/src/sequence_extensions/flow/_internal/config` owns internal `Unset`/`OptionChecks`, defaults and validation/signature helpers, `FlowContext`, execution `ContextVar`, and `Context` frame/execution scopes.
- `packages/flow/src/sequence_extensions/flow/_internal/planning` owns `PlanDocument` (`document.py`), `PlanBinding` (`binding.py`), `PlanSchema` (`schema.py`), and `NodeResolver` (`resolution.py:29`) for `flow-plan/3` build/validate/load/write, plan binding/validation, schema, overlays, node/gather construction, and overrides/reset.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:99` owns `NodeFunction` (`node` alias) and `.submit()`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/gather.py:47` owns `Gather` (`gather` alias), `Slot`, and gather-kind template/dependency metadata; `gather()` plans/fills containers with cycle/depth guards and shape preservation and creates gather nodes via `NodeResolver.gather_node`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/bridge.py:9` owns `_CompletionTracker` and (`:58`) `_NodeBridge`: the single per-pass completion source, a flow-owned completion `Future` per node mirroring the public `Evaluation` via `add_done_callback`, and condition/version notification for the run loop and cancellation.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node_future.py:12` owns `NodeFuture`: each node occurrence's persistent `RecursiveFuture` construction, its rebuild signature (kind, process flag, function, timeout, retries, retry_delay, save_payloads), and gather's `AttemptExecution.collect_unwrapped` choice (`process=False`).
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:37` owns `Pass`: one pass's node-to-persistent-future map, reuse with refreshed arguments or rebuild via `NodeFuture` on config change, bridge/tracker registration and submission (`future_bridge`, `submit`, completion queries/notification), policy/process headers, attempt callbacks, returned-work timeout on the bridge completion, and cancellation.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:62` owns `AttemptState`, `AttemptExecution` (body execution, argument unwrapping, deadlock guard, gather-template `collect_unwrapped`), and `AttemptRecords` for shared attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/direct.py:16` owns `Direct` for direct plain-call execution in the caller thread with attempt logging, calling public `RecursiveFuture.run()` and `.result()` and resolving returned `RecursiveFuture`/plain `Future` chains inline to their final value (a cyclic chain raises `RuntimeError`).
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:16` owns `Finalize`: completion-based run finalization, pending-attempt settlement, ordered records (gather nodes produce none), failed-node paths, and FlowNode/gather/final_errors cause resolution from bridge completions and `RecursiveFuture.failure_origin`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:62` owns `ProcessChild` (`run_child_attempt` alias): process child entry, record buffer, `ChildResult`/`ChildFailure` transport, and record draft.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pickle.py:16` owns `NodePickling` for node-function pickle transport and per-module alias.
- `packages/flow/src/sequence_extensions/flow/_internal/recording` owns `RunLog` writer/reader (`runlog.py`), `Records` record constructors (`records.py`), `AttemptRecording` attempt-record assembly (`attempts.py`), and `Serialize` serialization (`serialize.py`) with strict JSON and fixed clock.
- `packages/flow/src/sequence_extensions/schemas` owns the checked-in normative `flow-plan/3` JSON Schema.

Nodes and graphs share submission through `FlowContext`; each `FlowNode` occurrence owns one
persistent `RecursiveFuture`, built by `NodeFuture` at construction and reused across resolve/run passes,
rebuilt only when its kind, function, process flag, or effective policy changes, with arguments refreshed
for each pass. `gather` is a future-backed node kind with template/dependency metadata whose future runs
`AttemptExecution.collect_unwrapped` with `process=False` and stays transparent in plans and logs. The pass
engine submits each future through `RecursivePool.submit`; the bridge tracker owns the single
completion source and mirrors the returned public `Evaluation` via `add_done_callback` into a flow-owned
completion future, notifying a condition on every change. It passes the guard hook and collects
attempt records from `on_attempt` (or process child replay); the executor owns the run lifecycle.
Flow reaches the futures library only through public surfaces — `validate`, `RecursiveFuture.run()`/
`.result()`, `failure_origin`, and `RecursivePool.submit`'s public `Evaluation` — with no private futures module
import. Flow owns DAG scheduling, the run log, verdicts, and process records; futures owns only its public API.
Recording stays free of execution imports except the `RecursiveFuture` type in serialization; the plan document
and schema are the contract owned by (Flow-plan/3 is the wire contract) `INFO-049`.
