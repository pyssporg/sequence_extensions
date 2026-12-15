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
- `_graph.py` defines `FlowGraph`, `FlowNode`, identity lookup, policy resolution, invalidation, pruning, `blocked`/`partial`/`children`.
- `_params.py` defines `_ParamSpec`, `_build_param_specs`, `_build_root_specs`, call layout, and `_declared_policy`.
- `_executor.py` defines `FlowExecutor`, `Run`, construct/resolve/set_auto_resolve/override/reset/export/run, cancellation watcher, run-log lifecycle, and the plan load/export bridge.
- `_config/options.py` holds internal `UNSET`, defaults, validation, and signature helpers.
- `_config/context.py` holds `RunContext`, the execution `ContextVar`, `frame_scope`, `execution_scope`, and worker/body markers.
- `_planning/document.py` builds, validates, loads, decodes, and writes `flow-plan/3` documents.
- `_planning/binding.py` validates a plan against the root signature and reachable node functions, binds root inputs, and stores per-identity plan entries.
- `_planning/schema.py` builds the draft 2020-12 schema from plain data.
- `schemas/flow-plan-3.schema.json` is the checked-in normative schema, shipped as package data.
- `_execution/node.py` defines `@node`, `NodeFunction`, policy validation, and `.submit()`.
- `_execution/gather.py` plans/fills gather templates with cycle/depth guards and shape preservation.
- `_execution/pass_engine.py` defines `_Pass`, which builds a `GraphFuture` per node, resolves policy, prepares process headers, records attempts, settles returned futures, and cancels pending work.
- `_execution/attempt.py` defines attempt state, body execution, the deadlock guard, and shared attempt-record assembly.
- `_execution/direct.py` runs a plain call synchronously in the caller thread and logs its attempts.
- `_execution/finalize.py` finalizes a run, settles pending attempts, orders records, and computes failed-node paths.
- `_execution/process.py` defines the child attempt entry, record buffer, `_ChildResult`/`_ChildFailure` transport, and child-side record draft.
- `_execution/pickle.py` carries node-function pickle transport and the per-module spawn-stable alias.
- `_execution/cancellation.py` derives the failing dependency behind a cancelled future chain.
- `_recording/runlog.py` defines `RunLog`, the schema-3 writer/reader, `open`/`write`/`close`/`abandon`, `filter`, `summarize`, and fixed-clock reference mode.
- `_recording/records.py` constructs node, run, and skip records and the run id/clock.
- `_recording/attempts.py` assembles one node attempt record from resolved policy, sources, and attempt facts.
- `_recording/serialize.py` defines `jsonable`, strict JSON bytes, and deterministic sets/nested keys.
- `_version.py` holds the package `__version__` written into `run_start`.

The distribution is `sequence-extensions-engine`, declared in `packages/flow/pyproject.toml`; tests live in `packages/flow/tests/`, docs in `packages/flow/docs/`, and the schema travels as package data under `sequence_extensions.schemas`.
