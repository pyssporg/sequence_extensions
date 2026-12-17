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

- `packages/flow/src/sequence_extensions/flow/_internal/execution/node.py:12` defines `@node`, `NodeFunction`, policy validation, and `.submit()`.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/gather.py:122` plans/fills gather templates with cycle/depth guards and shape preservation.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:43` defines `Pass`, which builds a `GraphFuture` per node, resolves policy, prepares process headers, records attempts, settles returned futures, and cancels pending work.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:18` defines attempt state, body execution, the deadlock guard, and shared attempt-record assembly.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/direct.py:19` runs a plain call synchronously in the caller thread and logs its attempts.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:173` finalizes a run, settles pending attempts, orders records, and computes failed-node paths.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/process.py:62` defines the child attempt entry, record buffer, `ChildResult`/`ChildFailure` transport, and child-side record draft.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/pickle.py:16` carries node-function pickle transport and the per-module spawn-stable alias.
- `packages/flow/src/sequence_extensions/flow/_internal/execution/cancellation.py:18` derives the failing dependency behind a cancelled future chain.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/runlog.py:172` defines `RunLog`, the schema-3 writer/reader, `open`/`write`/`close`/`abandon`, `filter`, `summarize`, and fixed-clock reference mode.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/records.py:101` constructs node, run, and skip records and the run id/clock.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/attempts.py:8` assembles one node attempt record from resolved policy, sources, and attempt facts.
- `packages/flow/src/sequence_extensions/flow/_internal/recording/serialize.py:89` defines `jsonable`, strict JSON bytes, and deterministic sets/nested keys.
