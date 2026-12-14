---
id: INFO-055
type: info
title: Which files make up the package
summary: File-by-file map of packages/flow/src/sequence_extensions/flow, the packaged flow-plan/2 schema, the distribution, tests, and docs
date: 2026-12-10
status: current
---

# Which files make up the package

## Purpose

The engineer locating a flow behaviour uses this node to find the module that owns it; without it, changes land in the wrong private package or duplicate a role across execution, planning, and recording.

---

The flow distribution owns one import package at `packages/flow/src/sequence_extensions/flow/`, the schemas beside it, and the tests and docs beside the package.

- `packages/flow/src/sequence_extensions/flow/__init__.py` is the public surface: it imports the supported names from the private subpackages and fixes `__all__`.
- `packages/flow/src/sequence_extensions/flow/_config/options.py` defines `RunOptions`, `NodePolicy`, `UNSET`, input binding, and parameter filling.
- `packages/flow/src/sequence_extensions/flow/_config/context.py` defines `RunContext` and the `ContextVar` that carries node path, attempt, worker state, and attempt tokens.
- `packages/flow/src/sequence_extensions/flow/_planning/dag.py` holds the construct-only DAG pass: a claim-only `GraphPool` bind, scope guards, node lookup, and the argument-name map.
- `packages/flow/src/sequence_extensions/flow/_planning/document.py` implements the `flow-plan/2` document interface: `plan_document`, `plan_manifest`, `apply_override`, and `execute_plan`.
- `packages/flow/src/sequence_extensions/flow/_planning/schema.py` builds the draft 2020-12 plan schema from plain Python data through `plan_schema`.
- `packages/flow/src/sequence_extensions/schemas/flow-plan-2.schema.json` is the checked-in normative schema, shipped as package data in the wheel and sdist.
- `packages/flow/src/sequence_extensions/flow/_execution/node.py` defines `@node` and `NodeFunction`, including policy resolution and `submit()`.
- `packages/flow/src/sequence_extensions/flow/_execution/attempt.py` holds `_AttemptRunner`, the iterative retry, backoff, timeout, and settlement loop.
- `packages/flow/src/sequence_extensions/flow/_execution/futures.py` defines `FlowOutcome`, `FlowFuture`, `NodeTimeoutError`, and the blocking guard.
- `packages/flow/src/sequence_extensions/flow/_execution/gather.py` plans and fills the `gather` template, with cycle and depth guards and shape preservation.
- `packages/flow/src/sequence_extensions/flow/_execution/pickle.py` carries node-function pickle transport and the process-pool alias.
- `packages/flow/src/sequence_extensions/flow/_execution/process_pool.py` defines `ProcessGraphPool` and `ProcessDispatchError`, with parent-side record replay.
- `packages/flow/src/sequence_extensions/flow/_execution/settle.py` drains outcomes, settles an owned pool, replays worker records, and writes skip records.
- `packages/flow/src/sequence_extensions/flow/_execution/run.py` defines `execute_flow`, `Run`, and the run attempt that owns identity, pool ownership, and retries.
- `packages/flow/src/sequence_extensions/flow/_execution/_timeout.py` holds the shared timeout-thread helper.
- `packages/flow/src/sequence_extensions/flow/_recording/runlog.py` defines `RunLog`, the schema 2 writer and reader, the reading toolkit, fixed-clock reference mode, and abandon.
- `packages/flow/src/sequence_extensions/flow/_recording/records.py` constructs node, run, and skip records, the error field, jsonable arguments, the UTC clock, safe node names, and the run id.
- `packages/flow/src/sequence_extensions/flow/_recording/serialize.py` defines `jsonable`, strict JSON bytes, and deterministic sets and nested keys.
- `packages/flow/src/sequence_extensions/flow/_recording/diff.py` defines diff identity, the occurrence multiset, and record comparison.

The distribution is `sequence-extensions-engine`, declared in `packages/flow/pyproject.toml`; tests live in `packages/flow/tests/`, docs in `packages/flow/docs/`, and the schema travels as package data under `sequence_extensions.schemas`.
