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

- The package is one public `__init__` over the private `_internal` subpackage plus the packaged schema; `packages/flow/src/sequence_extensions/flow/_internal/graph.py:120` owns private `FlowNode` occurrence metadata and (`:303`) `FlowGraph`; `GraphNodes` (`:13`) provides node collection, `resolved_value` (futures-derived resolution state), and `substitute_refs`; `FlowGraph` owns nodes, identity, policy, invalidation/pruning metadata, `blocked_frontier`/`dependents`, `find`, `records`, and each occurrence's persistent `RecursiveFuture`.
- `packages/flow/src/sequence_extensions/flow/_internal/occurrences.py:12` owns the weak occurrence registry mapping future handles to metadata (`register_occurrence`, `occurrence_of`).
- `packages/flow/src/sequence_extensions/flow/_internal/params.py:64` owns `ParamSpec` and `Params`: parameter/root specs and layout derived from futures `RecursiveFuture.describe_call`, runtime args, and declared policy extraction (no execution-call builder).
- `packages/flow/src/sequence_extensions/flow/_internal/executor.py:29` owns `FlowExecutor` operations, `Run`, construct, resolve/run dispatch through sessions, plan load/export, and declared-graph validation through public `validate` (`CycleError` before execution).
- `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:27` owns `OperationSession`, `ResolveSession` (`RecursivePool.submit(future)` with flow's resolve-mode pending-return envelope and returned provisional snapshot dict, no stored node values), and `RunSession` (single root `RecursivePool.submit`, lazy expansion, run-log lifecycle from futures callbacks, cancellation watcher, finalization, verdict, persistent-future-state clearing at run start).
- `packages/flow/src/sequence_extensions/flow/_internal/config` owns internal `Unset`/`OptionChecks`, defaults and validation/signature helpers, `FlowContext`, execution `ContextVar`, and `Context` frame/execution scopes.
- `packages/flow/src/sequence_extensions/flow/_internal/planning` owns `PlanDocument` (`document.py`), `PlanBinding` (`binding.py`), `PlanSchema` (`schema.py`), and `NodeResolver` (`resolution.py:30`) for `flow-plan/3` build/validate/load/write, plan binding/validation, schema, overlays, node/gather construction, and overrides/reset with future sync.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:98` owns `NodeFunction` (`node` alias): a call returns a fresh lazy `RecursiveFuture` handle (detached root outside a graph, registered occurrence inside one), `.submit()` is a compatibility alias that requires an active graph, returns the same lazy handle without scheduling work, and process-worker calls are rejected.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/gather.py:48` owns `Gather` (`gather` alias), `Slot`, and gather-kind template/dependency metadata; `gather()` plans/fills containers with cycle/depth guards and shape preservation and creates gather nodes via `NodeResolver.gather_node`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node_future.py:22` owns `NodeFuture`: one persistent `RecursiveFuture` built with real call args (thread wrapper preserving signature; picklable process `ProcessBody` exposing it), `sync` through futures input/policy overrides (`override`, `override_arguments`, `override_policy`), and gather's `AttemptExecution.collect_unwrapped` (`process=False`).
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:57` owns `Pass`: observer/runtime for occurrence futures (registration, policy/process headers, `on_attempt` record groups, `on_resolved` resolved-outcome records with returned work followed, cancellation); it has no eager threads, no detached drain, no per-node scheduler, and no completion view.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:63` owns `AttemptState`, `AttemptExecution` (body execution, argument unwrapping, deadlock guard, gather-template `collect_unwrapped`), and `AttemptRecords` for attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:15` owns `Finalize`: resolved-outcome run finalization without writing values or errors onto occurrence metadata, pending-attempt settlement, ordered records (gather nodes produce none), failed-node paths, cause resolution from recorded outcomes and their origins, and root value/error selection.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:37` owns `ProcessBody` and (`:55`) `ProcessChild` (`run_child_attempt` alias): picklable child entry, record buffer, `ChildResult`/`ChildFailure` transport, and child-record draft.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pickle.py:1` is the pickle-transport facade over `NodePickling` and its alias helpers in `node.py`.
- `packages/flow/src/sequence_extensions/flow/_internal/recording` owns `RunLog` writer/reader (`runlog.py`), `Records` (`records.py`), `AttemptRecording` (`attempts.py`), `Payloads` (`payloads.py`), and `Serialize` (`serialize.py`) with strict JSON and fixed clock.
- `packages/flow/src/sequence_extensions/schemas` owns the checked-in normative `flow-plan/3` JSON Schema.

Node calls and graphs share registration through `FlowContext`; each occurrence owns one persistent `RecursiveFuture` created with its real call args and never rebuilt. `Pass` is an observer/runtime; `run` submits the root future once to `RecursivePool`, every executed node is reachable through returned work, argument dependencies, or `gather` (a dropped handle is an unexecuted occurrence), `on_attempt` hooks assemble records, and `on_resolved` records resolved node outcomes. Futures owns graph scheduling, dependency and returned-work resolution, per-attempt timeout enforcement, policy override, and downstream invalidation; flow owns audit, policy precedence, plan, log, identity, process envelope, and occurrence metadata. Flow reaches futures through public names only (`validate`, `RecursiveFuture`, `RecursivePool`); recording stays free of execution imports except the `RecursiveFuture` type in serialization. The plan document and schema are the contract owned by (Flow-plan/3 is the wire contract) `INFO-049`.
