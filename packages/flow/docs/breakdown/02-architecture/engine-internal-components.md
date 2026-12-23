---
id: INFO-054
type: info
title: Engine internal components
summary: Private subpackage map of sequence_extensions.flow — configuration, graph/executor, planning, execution helpers, recording, and the packaged plan schema
date: 2026-12-22
status: current
---

# Engine internal components

## Purpose

The engineer changing the flow engine uses this node to see which private subpackage owns each
concern; without it, changes land in the wrong seam and duplicate responsibilities.

---

- The package is one public `__init__` over private `_internal` plus the packaged schema. `packages/flow/src/sequence_extensions/flow/_internal/graph.py:16` owns `GraphNodes`, the single transient audit projection over public futures outcomes, origins, `returned_dependency`, and graph shape; it also maps futures to occurrences in deterministic graph order. Ordinary runtime reads use `GraphShape`; only finalization of an already-recorded cycle uses the identity-seen public-state fallback. `FlowNode` (`:103`) and `FlowGraph` (`:282`) own occurrence metadata, identity, policy, invalidation/pruning, inspection members, and persistent futures. `dependents` uses `GraphShape` plus pending construction-only direct returns; invalidation clears those construction snapshots.
- `packages/flow/src/sequence_extensions/flow/_internal/occurrences.py:12` owns the weak future-to-occurrence registry.
- `packages/flow/src/sequence_extensions/flow/_internal/params.py:64` owns `ParamSpec` and `Params`: resolved parameter/root specs and invocation propagation from public `describe_call`, with no layout or raw-call cache. Plan signature descriptors use public `describe_parameters`.
- `packages/flow/src/sequence_extensions/flow/_internal/executor.py:29` owns `FlowExecutor`, `Run`, graph operations, sessions, plan load/export, and public declared-cycle validation. Raw direct expansion passes pending handles unchanged, propagates `BaseException` unchanged, and records only a direct returned occurrence in construction-only `_construct_return_refs`; raw construction performs no futures evaluation.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:27` owns operation contexts, lazy resolve with direct `RecursiveFuture.run()` and one pool fallback for returned dependencies, and the single-root run lifecycle. Resolve snapshots are transient and write no log or node values.
- `packages/flow/src/sequence_extensions/flow/_internal/config` owns `Unset`/`OptionChecks`, executor defaults, contexts, and scopes. `options.py` delegates attempt defaults/runtime validation to `AttemptPolicy`; `policy.py` retains sparse defaults, plan/schema mapping, and flow-owned `save_payloads`.
- `packages/flow/src/sequence_extensions/flow/_internal/planning` owns `StructuralPlanDocument`, `ValueCodec`, `StructuralBinding`, and current-only `PlanDocument`, `RootBinding`, and `NodeResolver` for v4 override/exploration and synchronization.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:98` owns `NodeFunction`; calls return fresh lazy handles and process-worker calls are rejected. `gather.py:48` owns gather templates, dependency metadata, and shape-preserving construction. `node_future.py:22` owns one persistent future per occurrence and public futures input/policy synchronization.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:29` owns `Pass`, the observer/runtime for registration and `on_attempt` record groups. Raw fallback slots come from public `future.arguments`; `Pass` has no outcome, raw-argument, or final-error cache and no scheduler or cancellation role.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:20` owns body execution and record assembly. Pending record ordinals come from callbacks; in-body parent identity and returned-work aggregate duration remain flow audit state.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:16` owns `Finalize`: pending settlement, ordered records, failed-node paths, root verdict/value, and process replay from the `GraphNodes` projection and futures-reported causes. It performs no duplicate dependency-cause walk and delegates reachability to `GraphNodes`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:36` owns process bodies, child attempts, record buffers, and child result/failure transport.
- `packages/flow/src/sequence_extensions/flow/_internal/recording` owns `RunLog`, record construction, payload sidecars, strict JSON, and fixed-clock behavior. `packages/flow/src/sequence_extensions/schemas` owns only the normative current `flow-plan/4` schema.

Each occurrence keeps one persistent `RecursiveFuture`. Returned work must be direct or explicitly wrapped in `gather(...)`/futures `unpack(iterable)`; bare containers remain opaque. Futures owns runtime graph and execution mechanics, while flow keeps occurrence identity, plan, audit, gather, and run coordination (`packages/umbrella/docs/breakdown/02-architecture/components.md:29`). Flow crosses that boundary only through public futures names. The plan document and schema are the contract owned by (Flow-plan/4 is the only plan wire contract) `INFO-049`.
