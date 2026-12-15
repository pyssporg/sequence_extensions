---
id: INFO-055
type: info
title: Which files make up the package
summary: File-by-file map of packages/flow/src/sequence_extensions/flow, the packaged flow-plan/3 schema, the distribution, tests, and docs
date: 2026-12-10
status: current
---

# Which files make up the package

## Purpose

The engineer locating a flow behaviour uses this node to find the module that owns it; without it, changes land in the wrong private package or duplicate a role across graph, execution, planning, and recording.

---

The flow distribution owns one import package at `packages/flow/src/sequence_extensions/flow/`, the schemas beside it, and the tests and docs beside the package.

- `__init__.py` is the public surface: exactly `node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, `RunLog`.
- `_graph.py` defines `FlowGraph`, `FlowNode`, parameter specs, policy resolution, identity lookup, invalidation, pruning, `blocked`/`partial`/`children`.
- `_executor.py` defines `FlowExecutor`, `Run`, construct/resolve/override/reset/export/run, GraphFuture orchestration, attempt/log collection, cancellation watcher, direct-call execution, plan bridge, and node-function registry discovery.
- `_config/options.py` holds internal `UNSET`, validation and signature helpers.
- `_config/context.py` holds `RunContext`, `AttemptToken`, the execution `ContextVar`, and the frame scope.
- `_planning/document.py` builds, validates, searches, decodes, and writes `flow-plan/3` documents.
- `_planning/schema.py` builds the draft 2020-12 schema from plain data.
- `schemas/flow-plan-3.schema.json` is the checked-in normative schema, shipped as package data.
- `_execution/node.py` defines `@node`, `NodeFunction`, policy validation, and `.submit()`.
- `_execution/gather.py` plans/fills gather templates with cycle/depth guards and shape preservation.
- `_execution/process.py` defines the child attempt entry, `_ChildResult`/`_ChildFailure` record transport, and child-side record draft.
- `_execution/pickle.py` carries node-function pickle transport and the per-module spawn-stable alias.
- `_execution/cancellation.py` derives the failing dependency behind a cancelled future chain.
- `_recording/runlog.py` defines `RunLog`, the schema-3 writer/reader, `filter`, `summarize`, fixed-clock reference mode, and abandon.
- `_recording/records.py` constructs node, run, and skip records and the run id/clock.
- `_recording/serialize.py` defines `jsonable`, strict JSON bytes, and deterministic sets/nested keys.

The distribution is `sequence-extensions-engine`, declared in `packages/flow/pyproject.toml`; tests live in `packages/flow/tests/`, docs in `packages/flow/docs/`, and the schema travels as package data under `sequence_extensions.schemas`.
