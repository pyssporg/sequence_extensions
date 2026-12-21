---
id: INFO-063
type: info
title: Execution and recording modules
summary: File map of flow execution helpers and recording modules, from node submission through process records and serialization
date: 2026-12-15
status: current
---

# Execution and recording modules

## Purpose

The engineer locating a flow execution or recording behaviour uses this node to find the module
that owns it; without it, changes land in the wrong helper or duplicate a role across record seams.

---

The core, configuration, planning, and schema files are (Which files make up the package)
`INFO-055`; these modules own execution and recording.

- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:99` defines `NodeFunction` (`node` decorator alias), policy validation, and `.submit()`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/gather.py:47` defines `Gather` (`gather` alias), which plans/fills gather templates with cycle/depth guards and shape preservation, creates gather-kind nodes through `NodeResolver.gather_node` carrying template/dependency metadata, and calls `on_submitted`; `Slot` owns `make_slot`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/bridge.py:9` defines `_CompletionTracker` and (`:58`) `_NodeBridge`, the flow-private single completion source (no separate completion map): one flow-owned completion `Future` per node mirroring the public `Evaluation` via `add_done_callback`, with condition/version notification and cancellation notifications.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node_future.py:12` defines `NodeFuture`, which builds and configures each node occurrence's persistent `RecursiveFuture` and its rebuild signature (kind, process flag, function, timeout, retries, retry_delay, save_payloads); gather uses `AttemptExecution.collect_unwrapped` with `process=False`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:37` defines `Pass`, one resolve/run pass's node-to-persistent-future map, registration and submission through the bridge/tracker (`future_bridge`, `submit`, `completion_for`, completion version/wait/notify), reuse of a node's future with refreshed arguments or rebuild through `NodeFuture` when its configuration changes, policy resolution, process headers, attempt callbacks, returned-work timeout on the bridge completion (cancelling the returned future and bridge completion and notifying the tracker), and cancellation of the node future, returned futures, and bridge completion.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:26` defines `OperationSession`, `ResolveSession`, and `RunSession`, which set up each operation's context and pass; resolve walks dependency closures, while run clears persistent future state, owns the run log, cancellation watcher, completion-condition drive loop, finalization, and verdict.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:62` defines `AttemptState`, `AttemptExecution` (body execution, argument unwrapping, the deadlock guard, and `collect_unwrapped` for gather templates), and `AttemptRecords` for shared attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/direct.py:16` defines `Direct`, which runs a plain call synchronously in the caller thread through public `RecursiveFuture.run()` and `.result()`, resolves returned `RecursiveFuture`/plain `Future` chains inline to their final value (a cyclic chain raises `RuntimeError`), and logs its attempts.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:16` defines `Finalize`, which finalizes a run from each node's bridge completion, settles pending attempts, orders records (gather nodes produce no records), computes failed-node paths, unwraps the root's final value into `Run.result`, and resolves FlowNode/gather/final_errors causes in `Finalize.dependency_error_for_node`, reading a returned future's failure cause from public `RecursiveFuture.failure_origin`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:62` defines `ProcessChild` (`run_child_attempt` alias), the child attempt entry, record buffer, `ChildResult`/`ChildFailure` transport, and child-side record draft.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pickle.py:16` defines `NodePickling` for node-function pickle transport and the per-module spawn-stable alias.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/runlog.py:78` defines `RunLog`, the schema-4 writer/reader, `open`/`write`/`close`/`abandon`, `filter`, `summarize`, fixed-clock reference mode, and the lock/timing/stamp/ordering helpers.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/records.py:22` defines `Records`, which constructs node, run, and skip records and the run id/clock.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/attempts.py:8` defines `AttemptRecording`, which assembles one node attempt record from resolved policy, sources, and attempt facts.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/serialize.py:30` defines `Serialize` (`jsonable` alias), strict JSON bytes, and deterministic sets/nested keys.
