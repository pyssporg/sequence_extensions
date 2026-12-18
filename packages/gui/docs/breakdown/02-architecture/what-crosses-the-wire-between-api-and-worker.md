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

- `JobRequest`, `ResolveRequest`, `WorkerRequest`, `WorkerResult`, `JobStatus`, and the file payloads live in one module.
- The plan crosses as a plain JSON object whose shape is the engine's `flow-plan/3` schema, checked by `schema.py`; no pydantic plan mirror exists.
- `JobRequest` carries `flow_file`, optional `flow_name`, and the optional `plan` document; `ResolveRequest` adds optional `target` (`name` and optional `path`/`instance`); `WorkerRequest` adds `mode` (`plan`, `execute`, `discover`, or `resolve`) and `log_dir`. Absent fields stay absent, and the plan, when present, is authoritative.
- `WorkerResult` carries the plan, `resolved` node snapshots (`name`, `path`, `instance`, `provisional`, `value`), the run account, warnings, and any error; `WorkerResult.plan` preserves the engine document and fills only GUI annotations, including node display keys `provisional` and `resolved_value`.
- `to_engine_plan()` strips GUI parameter keys `editable`/`note` and node keys `provisional`/`resolved_value` (`GUI_PARAM_KEYS`, `GUI_NODE_KEYS`).
- The API writes a request and the worker writes a result; neither shares memory with the other.
