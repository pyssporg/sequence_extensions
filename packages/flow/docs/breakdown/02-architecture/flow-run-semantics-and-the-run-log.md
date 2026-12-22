---
id: INFO-059
type: info
title: Flow run semantics and the run log
summary: Cancellation and failure semantics, run-log record kinds, strict serialization, process mode, log reading, and accepted limits
date: 2026-12-21
status: current
---

# Flow run semantics and the run log

## Purpose

The engineer implementing or auditing run execution uses this node to know run semantics, log record
kinds, and accepted limits; without it, cancellation, failure rows, and log guarantees diverge from the
implementation.

---

The run owns the executed truth of a run; these semantics and record kinds follow from the public split in (Flow engine — graph value, executor service, and the run log) `INFO-011`.

- `fixed_clock` reference mode buffers records and flushes at close in canonical order with pinned id, timing, and worker; a fixed path is exclusive across threads and POSIX processes.
- `run` clears each occurrence's persistent-future state, then evaluates lazily: bodies run on their persistent futures as the graph expands, child handles register new occurrences, and inspection values are never reused.
- Each occurrence owns one persistent `RecursiveFuture` created with real call arguments (thread wrapper preserving signature; process `ProcessBody` exposing it), reused across `resolve`/`run` passes and never rebuilt; policy/input sync uses futures `override_policy`/`reset_policy` and `override`/`reset_input`/`override_arguments`/`reset_arguments`. Overrides invalidate through futures, while graph rebuild/prune metadata remains for dynamic descendants. `ResolveSession` evaluates lazily via direct `RecursiveFuture.run()` on each needed occurrence future after its argument dependencies resolve, falling back to one `RecursivePool.submit(future)` evaluation when a dependency's raw result is a returned future so futures resolves that dependency's returned work; the target's own returned work stays pending. It returns a provisional snapshot dict derived from graph futures outcomes (no run log, no stored node values, no resolve-result envelope); explicit target snapshots include all complete nodes, frontier snapshots omit nodes with returned references. `run` submits the root future once to `RecursivePool`; every executed node is reachable through returned work, argument dependencies, or `gather`, and a dropped handle is an unexecuted occurrence. `Pass` is an observer/runtime; `GraphNodes.outcome` projects each occurrence's transient audit outcome (status, value, error, origin) from futures outcome and failure-origin state, following returned futures through `future.result()` (containers stay opaque), with no result hook or outcome store; futures outcome and failure origin supply skip causes. `Run.result` (with root value and `run_end.result`) is the actual final value; run/finalize writes no values or errors onto occurrence metadata.
- `gather` is a normal future-backed node with template and dependency metadata: its persistent future runs `AttemptExecution.collect_unwrapped` with `process=False`, and it is transparent in plans (`kind: "gather"`, empty `params`) and logs (no node records; dependencies attributed to the consumer). Node bodies return raw results; returned futures must be direct or explicit `gather(...)`/futures `unpack(iterable)`, and bare containers are opaque and not followed.
- Failures record `skipped` with reason `dependency failed` naming the nearest futures-reported failed dependency; flow maps occurrence/gather/final_errors causes from futures outcomes and failure origins into skip records, and records run-cancelled pending work as `cancelled (run failed)`; `failed_nodes` lists non-root error/skipped paths among reachable work.
- Futures enforces a node's timeout over that node's own attempt (its function body, thread or process child) and gives each retry a fresh limit; expiry reports the attempt as `timeout` (`TimeoutError`), abandons the attempt (killing a process child), and finalization keeps that `timeout` record and error. A parent's timeout does not bound returned work or child-subworkflow work; when a child times out, its record is `timeout` and the parent fails as `error` with the propagated `TimeoutError`.
- Cancellation uses a caller-owned `threading.Event`; accepted run cancellation and completion have one winner, and a later raw event never rewrites a completed verdict. Flow delegates its owned evaluation to futures uniform cancellation (`packages/futures/docs/breakdown/02-architecture/uniform-cancellation-policy.md:18`) and does not cancel occurrence or returned futures itself. Accepted cancellation records pending work as skipped and returns `cancelled` without raising, with a complete logical record at return. Success requires a resolved root result, including `None`; other rootless completion is an error. A cancelled scope is terminal; a later run creates a fresh evaluation, and same-graph rerun is rejected until all abandoned Python calls exit.
- `blocked_frontier` pairs nodes without a complete futures-derived value with unresolved argument dependencies; `dependents` is the forward complement over argument edges.
- Run-log records (schema 4) are `run_start`, one `node` record per attempt (`ok`, `error`, `timeout`, `cancelled`, or `skipped` at attempt 0), and `run_end`; a node record carries path, instance, attempt, parent attempt, dependencies, effective policy with sources (including `save_payloads`), inputs, timing, worker, and result/error.
- When policy sets `save_payloads`, each executed attempt writes JSON-projected args/kwargs and result or error to a sidecar under `<run_id>.payloads/` beside the log; its node record carries `payload: {"path": ..., "sha256": ...}`; skipped records carry no payload, and the sidecar uses the log's JSON projection rather than exact Python objects.
- Serialization: paths log path plus sha256; `summary=True` logs counts; cyclic/over-deep containers become markers; non-finite floats become typed markers; strict JSON (`allow_nan=False`) survives lone surrogates.
- Process mode runs each attempt in a fresh `spawn` child; the child buffers its record and the run replays it before `run_end`; a timed-out child is killed and the parent writes its timeout record. The root body runs on the driver; process-mode fan-out is built in the parent.

Log reading, the absent comparison member, and accepted limits are (Flow run-log reading and accepted limits) `INFO-062`. This node owns run semantics and log record kinds, and excludes the futures library and the use-case catalog.
