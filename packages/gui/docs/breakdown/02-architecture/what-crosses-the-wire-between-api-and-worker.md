---
id: INFO-033
type: info
title: What crosses the wire between API and worker
summary: One contracts module for the process models; the plan crosses as a plain JSON document
date: 2026-11-13
status: current
---

# What crosses the wire between API and worker

## Purpose

The reader changing the API-worker handoff uses this leaf to see which models cross the boundary and as what files; without it, the plan or request payload can drift between processes.

---

`contracts.py` defines every pydantic model that crosses between API and worker; the wire data is JSON files.

- `JobRequest`, `ResolveRequest`, `WorkerRequest`, `WorkerResult`, `JobStatus`, and the file payloads live in one module; `PlanResult`, `DiscoverResult`, `ResolveResult`, and `ExecuteResult` are mode-specific `WorkerResult` subclasses that narrow `mode`.
- The plan crosses as a lossless plain JSON object whose only supported shape is the engine's `flow-plan/4` schema, checked by `schema.py`; older versions are rejected as unsupported.
- `JobRequest` carries `flow_file`, optional `flow_name`, `plan`, fresh-only `root_inputs`, and `expand_auto`; `ResolveRequest` adds optional `target` (`name` and optional `path`/`instance`); `WorkerRequest` adds `mode` (`plan`, `execute`, `discover`, or `resolve`) and `log_dir`. Absent fields stay absent. Root inputs, explicit overrides, and exploration are authoritative; cached display data follows the engine.
- `ResolveTarget` validates that `name` is non-empty, `path` and `instance` are provided both or neither, and `instance` is at least 1.
- `WorkerResult` carries the synchronized plan, `resolved` node snapshots (`name`, `path`, `instance`, `provisional`, `value`), the run account, warnings, and any error. `WorkerResult.plan` is the pure engine document with no GUI annotations, default injection, or value re-encoding; Execute returns the post-execution view.
- `to_engine_plan()` returns a plain deep copy (the name is kept); no GUI keys are stripped because none are added.
- The API writes a request and the worker writes a result; neither shares memory with the other.
