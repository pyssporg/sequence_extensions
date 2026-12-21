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

The run owns the executed truth of a run; these semantics and record kinds follow from the public split
in (Flow engine — graph value, executor service, and the run log) `INFO-011`.

- `fixed_clock` reference mode buffers records and flushes at close in canonical order with pinned id,
  timing, and worker; a fixed path is exclusive across threads and POSIX processes.
- `run` clears provisional values and each node's persistent-future state, then evaluates lazily: bodies run on
  their persistent futures as the graph expands, child handles they call register new occurrences, and inspection
  values are never reused.
- Each `FlowNode` occurrence owns one persistent `RecursiveFuture`, built at construction and reused across
  `resolve`/`run` passes; a pass rebuilds it only when its kind, function, process flag, or effective policy
  changes, and otherwise refreshes its arguments with the current resolved call. `run` and `resolve` submit that
  future through `RecursivePool.submit` and observe the returned public `Evaluation` through a flow-private
  completion bridge mirrored via `add_done_callback`; returned handles and futures resolve through the bridge
  completion, and `Run.result` (with the root `FlowNode.value` and `run_end.result`) is the actual final value.
  The bridge/tracker is the single completion source; the executor run loop waits on completion condition changes.
- `gather` is a normal future-backed node with template and dependency metadata: its persistent future runs
  `AttemptExecution.collect_unwrapped` with `process=False`, and it stays transparent in plans (`kind: "gather"`,
  empty `params`) and the run log (no node records; its dependencies are attributed to the consuming node).
- Failures record a `skipped` row with `reason` `dependency failed` naming the nearest failed dependency; flow resolves
  FlowNode/gather/final_errors causes in `Finalize.dependency_error_for_node` from each node's bridge completion
  and reads a returned future's failure cause from public `RecursiveFuture.failure_origin`, while run-cancelled
  pending work records `cancelled (run failed)`; `failed_nodes` lists non-root error/skipped paths, including
  fire-and-forget failures. A failure or cancellation inside returned work surfaces through the completion.
- A returned-future timeout observes the node's bridge completion: expiry marks the attempt timed out, cancels the
  returned future and completion, notifies the completion tracker, and finalization records a `timeout`
  row with `TimeoutError`.
- Cancellation uses a caller-owned `threading.Event`; pending work is skipped, running bodies are not
  preempted in thread mode, child processes stop through `RecursiveFuture.cancel()`, cancellation cancels each node's
  persistent `RecursiveFuture`, its returned futures, and its bridge completion, notifies the completion condition,
  late results stay out of the log, and the run record ends `cancelled` without raising.
- `blocked_frontier` pairs stopped nodes with unresolved dependencies; `dependents` is the forward complement over argument edges.
- Run-log records (schema 4) are `run_start`, one `node` record per attempt (`ok`, `error`, `timeout`, `cancelled`, or
  `skipped` at attempt 0), and `run_end`; a node record carries path, instance, attempt, parent attempt, dependencies, effective policy with sources (including `save_payloads`), inputs, timing, worker, and result/error.
- When a node policy sets `save_payloads`, each executed attempt writes its JSON-projected args/kwargs and result or error to a JSON sidecar under `<run_id>.payloads/` beside the log, and its node record carries `payload: {"path": "<relative sidecar path>", "sha256": "<hex>"}`; skipped records carry no payload, and the sidecar uses the log's JSON projection rather than exact Python objects.
- Serialization: paths log path plus sha256; `summary=True` logs counts; cyclic/over-deep containers become markers; non-finite floats become typed markers; strict JSON (`allow_nan=False`) survives lone surrogates.
- Process mode runs each submitted attempt in a fresh `spawn` child; the child buffers its record and the run
  replays it before `run_end`; a timed-out child is killed and the parent writes its timeout record. The root body runs on the driver; process-mode fan-out is built in the parent.

Log reading, the absent comparison member, and accepted limits are (Flow run-log reading and accepted limits)
`INFO-062`. This node owns run semantics and log record kinds, and excludes the futures library and the use-case catalog.
