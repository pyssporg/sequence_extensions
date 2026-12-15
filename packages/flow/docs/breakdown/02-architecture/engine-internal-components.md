---
id: INFO-054
type: info
title: Engine internal components
summary: Private subpackage map of sequence_extensions.flow — configuration, planning, execution, recording, and the packaged plan schema
date: 2026-12-10
status: current
---

# Engine internal components

## Purpose

The engineer changing the flow engine uses this node to see which private subpackage owns each concern; without it, execution, planning, recording, and configuration changes land in the wrong seam and duplicate responsibilities.

---

The flow package is one public `__init__` over four private subpackages plus the packaged schema. The split follows the engine's work: configuration travels with the call, planning reads a flow without executing it, execution runs nodes, and recording writes the run log.

| Subpackage | Owns |
| --- | --- |
| `_config` | Run options, node policy, `UNSET`, and the run `ContextVar` |
| `_planning` | Construct-only DAG, plan document, and schema builder |
| `_execution` | Node decorator, attempts, futures, gather, pools, settle, cancellation cause, run |
| `_recording` | Run-log writer and reader, records, serialization, diff |
| `schemas/` | The checked-in normative `flow-plan/2` JSON Schema |

`_config` holds `RunOptions`, `NodePolicy`, and `UNSET`, plus `RunContext` in one `ContextVar` carrying the run, node path, attempt, worker state, and attempt tokens. `_planning` holds the construct-only DAG pass (a claim-only `GraphPool` bind, scope guards, node lookup, argument-name map), the `flow-plan/2` document interface (`plan_document`, `plan_manifest`, `apply_override`, `execute_plan`), and `plan_schema`, which builds a draft 2020-12 schema from plain data so the engine stays zero-dependency. `_execution` holds the node decorator (`@node`, `NodeFunction`), the iterative attempt loop (`_AttemptRunner`), deferred results (`FlowFuture`, `FlowOutcome`, `NodeTimeoutError`), `gather`, pickle transport, `ProcessGraphPool`, the settle phase, the cancellation-cause derivation, the run boundary (`execute_flow`, `Run`), and the shared timeout helper. `_recording` holds the run-log writer and reader (`RunLog`, schema 2, the reading toolkit, fixed-clock reference mode, abandon), record construction, serialization policy (`jsonable`, strict JSON, deterministic sets and nested keys), and diff. `schemas/flow-plan-2.schema.json` is the checked-in normative artifact, and `plan_schema` is its generator.

## Seams

`ProcessGraphPool` subclasses `GraphPool` through the futures library's pool-extension hook, so process dispatch changes only where a node is submitted; the run's execution model is unchanged and is owned by (Flow engine — one node primitive over the futures library) `INFO-011`. A process worker buffers its attempt records and the parent replays them at settle time, so the run thread remains the only log writer. The plan document and schema are the contract owned by (Flow-plan/2 is the wire contract) `INFO-049`.
