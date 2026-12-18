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

- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:12` defines `NodeFunction` (`node` decorator alias), policy validation, and `.submit()`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/gather.py:33` defines `Gather` (`gather` alias), which plans/fills gather templates with cycle/depth guards and shape preservation; `Slot` owns `make_slot`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:34` defines `Pass`, which builds a `RecursiveFuture` per node, submits it through `RecursivePool.submit` and caches the returned pool-resolved completion future (distinct from `RecursiveFuture.future`), resolves policy, prepares process headers, records attempts, watches returned-work timeouts on the completion (settling the pending future through public `RecursiveFuture.settle_exception` only when no completion exists), and cancels the node future, returned futures, and completion.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:18` defines `AttemptState`, `AttemptExecution`, and `AttemptRecords` for attempt state, body execution, the deadlock guard, and shared attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/direct.py:13` defines `Direct`, which runs a plain call synchronously in the caller thread through public `RecursiveFuture.execute()` and `.result()`, resolves returned `RecursiveFuture`/plain `Future` chains inline to their final value (a cyclic chain raises `RuntimeError`), and logs its attempts.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:17` defines `Finalize`, which finalizes a run from each node's pool-resolved completion future, settles pending attempts, orders records, computes failed-node paths, unwraps the root's final value into `Run.result`, and resolves FlowNode/gather/final_errors causes in `Finalize.dependency_error_for_node`, reading a returned future's chain cause from public `RecursiveFuture.cancellation_cause()`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:62` defines `ProcessChild` (`run_child_attempt` alias), the child attempt entry, record buffer, `ChildResult`/`ChildFailure` transport, and child-side record draft.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pickle.py:16` defines `NodePickling` for node-function pickle transport and the per-module spawn-stable alias.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/runlog.py:78` defines `RunLog`, the schema-3 writer/reader, `open`/`write`/`close`/`abandon`, `filter`, `summarize`, fixed-clock reference mode, and the lock/timing/stamp/ordering helpers.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/records.py:22` defines `Records`, which constructs node, run, and skip records and the run id/clock.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/attempts.py:8` defines `AttemptRecording`, which assembles one node attempt record from resolved policy, sources, and attempt facts.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/serialize.py:30` defines `Serialize` (`jsonable` alias), strict JSON bytes, and deterministic sets/nested keys.
