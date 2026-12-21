---
id: INFO-063
type: info
title: Execution and recording modules
summary: File map of flow execution helpers and recording modules, from node submission through process records and serialization
date: 2026-12-21
status: current
---

# Execution and recording modules

## Purpose

The engineer locating a flow execution or recording behaviour uses this node to find the module
that owns it; without it, changes land in the wrong helper or duplicate a role across record seams.

---

The core, configuration, planning, and schema files are (Which files make up the package)
`INFO-055`; these modules own execution and recording.

- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:98` defines `NodeFunction` (`node` decorator alias), policy validation, lazy calls returning fresh `RecursiveFuture` handles (detached root or registered occurrence), the `.submit()` compatibility alias, `NodePickling`, and process-worker rejection.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/gather.py:48` defines `Gather` (`gather` alias), which plans/fills gather templates with cycle/depth guards and shape preservation, creates gather-kind occurrences through `NodeResolver.gather_node` carrying template/dependency metadata, and returns their future handle; `Slot` owns `make_slot`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node_future.py:22` defines `NodeFuture`, which builds each occurrence's one persistent `RecursiveFuture` with real call args (thread wrapper preserving signature; process `ProcessBody` exposing it), wires `on_attempt` and `on_resolved` callbacks, syncs arguments and policy through futures `override`/`override_arguments`/`override_policy`, and uses `AttemptExecution.collect_unwrapped` with `process=False` for gather.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:57` defines `Pass`, the observer/runtime over occurrence futures: registration, `on_resolved` resolved-outcome records with returned work followed, policy resolution, process headers, `on_attempt` record groups, and cancellation of futures and evaluation; it has no eager threads, detached drain, returned-work timer, or per-node scheduler.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:27` defines `OperationSession`, `ResolveSession`, and `RunSession`, which set up each operation's context and pass; resolve expands/materializes lazy children through occurrence futures, submits with `RecursivePool.submit(future)` and flow's resolve-mode pending-return envelope, and returns a provisional snapshot dict without storing node values, while run clears persistent future state, submits the root future once to `RecursivePool`, owns the run log from futures callbacks, cancellation watcher, finalization, and verdict.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:63` defines `AttemptState`, `AttemptExecution` (body execution, argument unwrapping, the deadlock guard, and `collect_unwrapped` for gather templates), and `AttemptRecords` for shared attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:15` defines `Finalize`, which finalizes a run from each occurrence's recorded resolved outcome, settles pending attempts, orders records (gather nodes produce no records), computes failed-node paths, unwraps the root's final value into `Run.result`, resolves occurrence/gather/final_errors causes in `Finalize.dependency_error_for_node` from recorded outcomes and their origins, and writes no values or errors onto occurrence metadata.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:37` defines `ProcessBody` (picklable body exposing the node signature) and (`:55`) `ProcessChild` (`run_child_attempt` alias), the child attempt entry, record buffer, `ChildResult`/`ChildFailure` transport, and child-side record draft.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pickle.py:1` is the pickle-transport facade re-exporting `NodePickling` and its helpers from `node.py`.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/runlog.py:79` defines `RunLog`, the schema-4 writer/reader, `open`/`write`/`close`/`abandon`, `filter`, `summarize`, fixed-clock reference mode, and the lock/timing/stamp/ordering helpers.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/records.py:22` defines `Records`, which constructs node, run, and skip records and the run id/clock.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/attempts.py:8` defines `AttemptRecording`, which assembles one node attempt record from resolved policy, sources, and attempt facts.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/payloads.py:16` defines `Payloads`, which writes and clears `save_payloads` sidecars and projects their documents.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/serialize.py:30` defines `Serialize` (`jsonable` alias), strict JSON bytes, and deterministic sets/nested keys.
