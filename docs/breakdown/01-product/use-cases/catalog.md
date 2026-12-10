---
id: INFO-010
type: info
title: Use cases
summary: The use-case catalog — core execution CP-016..CP-027, CP-029, CP-030, CP-056 under core/execution/, inspection CP-045, CP-049, CP-051, CP-055, CP-058..CP-061 under core/inspection/, shell CP-028 under shell/, headless CP-057 under headless/, GUI simple graph CP-038 under gui/; CP-031..CP-035 under planning/
date: 2026-10-14
status: current
---

# Use cases

## Purpose

The reader planning a campaign or checking coverage uses this catalog to find the capability leaf that owns a need; without it, the set is a flat file list.

---

Each leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, and where it fits; execution leaves also cite their evidence from the test suite.

The execution leaves under `core/execution/` are `CP-016`..`CP-027`, `CP-029`, `CP-030`, and `CP-056`; together they cover authoring in Python, concurrency and its bound, run cancellation, DAG ordering, retry and timeout, audit, parameters outside code, embedding, byte-stable logs, and composite nodes.

The inspection leaves under `core/inspection/` are `CP-045`, `CP-049`, `CP-051`, `CP-055`, and `CP-058`..`CP-061`; together they cover inspecting a flow before a run, controlling what an inspection may execute, re-inspecting with new parameters, saving or loading the inspection plan, seeing what depends on a step, knowing how much is inspected, discarding work an input change invalidates, and reading a step's records from a held flow.

The shell leaf under `shell/` is `CP-028`, the standalone `flow-runner` application that starts flows over the core library from a shell or pipeline.

The headless leaf under `headless/` is `CP-057`, the minimal one-call run unit a host program calls over the core; the shell and the GUI are richer, separate surfaces.

The GUI leaf under `gui/` is `CP-038`, which draws the plan as a simple graph; the folder also lists the core use cases the browser realizes.

The planning leaves under `planning/` are `CP-031`..`CP-035`, which cover seeing a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, and a text diff of two plan exports.
