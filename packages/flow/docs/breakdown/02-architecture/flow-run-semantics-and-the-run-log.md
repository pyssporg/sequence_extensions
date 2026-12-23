---
id: INFO-059
type: info
title: Flow run semantics and the run log
summary: Cancellation and failure semantics, run-log record kinds, strict serialization, process mode, log reading, and accepted limits
date: 2026-12-22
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
- `run` clears persistent-future state, submits the root once, and evaluates lazily as bodies register occurrences; only returned-work, argument, or gather-reachable nodes execute. Each occurrence reuses one persistent `RecursiveFuture`; input/policy changes use futures override/reset methods and invalidation, while flow retains dynamic-descendant rebuild/prune metadata. `resolve` directly runs needed occurrences after their arguments, uses one pool evaluation for a returned dependency, leaves target returned work pending, and returns provisional snapshots without a log or stored node values.
- `GraphNodes` is the single transient flow audit projection over futures outcomes, origins, and `returned_dependency`; bare containers remain opaque, and flow stores no outcomes or runtime returned edges. `Finalize` consumes that projection for records, verdict, and process replay rather than repeating dependency-cause walks. `Run.result` and `run_end.result` hold the actual final value; occurrence metadata receives no values or errors.
- `gather` is a future-backed node with template and dependency metadata: its persistent future runs `AttemptExecution.collect_unwrapped` with `process=False`, and it is transparent in plans (`kind: "gather"`, empty `params`) and logs (no node records; dependencies attributed to the consumer). Returned futures must be direct or explicit `gather(...)`/futures `unpack(iterable)`.
- Failures record `skipped` with reason `dependency failed` and the futures-reported cause; run-failed pending work is `cancelled (run failed)`. `failed_nodes` lists non-root error/skipped paths among reachable work. Reachability uses `GraphShape`, with an identity-seen public-state fallback only for an already-recorded cycle.
- Futures bounds each attempt of the node's own body with a fresh timeout per retry; expiry abandons the attempt, kills a process child, and preserves the `timeout` (`TimeoutError`) record. The limit excludes returned and child-subworkflow work; child `timeout` records propagate to the parent as `error`.
- A caller-owned `threading.Event` requests run cancellation. Flow delegates its owned evaluation under the canonical futures policy (`packages/futures/docs/breakdown/02-architecture/uniform-cancellation-policy.md:18`) and adds acceptance, verdict, and audit: accepted cancellation returns `cancelled` with a complete record; success requires a resolved root, including `None`; other rootless completion is an error; same-graph rerun waits for abandoned Python calls to exit.
- `blocked_frontier` pairs incomplete futures-derived values with unresolved argument dependencies. `dependents` maps `GraphShape` declared/recorded-returned edges into occurrence order and adds pending direct construction returns; graph invalidation clears that construction snapshot.
- Schema-4 records are `run_start`, one `node` per attempt, and `run_end`. Identity is `(node, path, instance)`, not arguments or order; `attempt` distinguishes retries. Node records carry `ok`/`error`/`timeout`/`cancelled`, or `skipped` at attempt 0, plus parent attempt, dependencies, policy sources, inputs, timing, worker, and result/error.
- When policy sets `save_payloads`, each executed attempt writes JSON-projected args/kwargs and result or error to a sidecar under `<run_id>.payloads/` beside the log; its node record carries `payload: {"path": ..., "sha256": ...}`; skipped records carry no payload, and the sidecar uses the log's JSON projection rather than exact Python objects.
- Serialization: containers retain every item; paths log path plus sha256; cyclic/over-deep containers become markers; non-finite floats become typed markers; strict JSON (`allow_nan=False`) survives lone surrogates.
- Process mode runs each attempt in a fresh `spawn` child; the child buffers its record and the run replays it before `run_end`; a timed-out child is killed and the parent writes its timeout record. The root body runs on the driver; process-mode fan-out is built in the parent.

Log reading, the absent comparison member, and accepted limits are (Flow run-log reading and accepted limits) `INFO-062`. This node owns run semantics and log record kinds, and excludes the futures library and the use-case catalog.
