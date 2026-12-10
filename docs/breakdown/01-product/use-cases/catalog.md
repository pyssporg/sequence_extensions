---
id: INFO-010
type: info
title: Use cases
summary: The use-case catalog — core execution CP-016..CP-027, CP-029, CP-030, CP-056 under core/execution/, inspection CP-045, CP-049, CP-051, CP-055 under core/inspection/, shell CP-028 under shell/, headless CP-057 under headless/, GUI simple graph CP-038 under gui/; CP-031..CP-035 under planning/
date: 2026-10-14
status: current
---

# Use cases

Each leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, and where it fits; execution leaves also cite their evidence from the test suite.

- **Execution — `core/execution/`** — `CP-016`..`CP-027`, `CP-029`, `CP-030`, `CP-056`: authoring in Python, concurrency and its bound, run cancellation, DAG ordering, retry and timeout, audit, parameters outside code, embedding, byte-stable logs, composite nodes.
- **Inspection — `core/inspection/`** — `CP-045`, `CP-049`, `CP-051`, `CP-055`: inspect a flow before a run, control what an inspection may execute, re-inspect with new parameters, and save or load the inspection plan.
- **Shell — `shell/`** — `CP-028`: the standalone `flow-runner` application starts flows over the core library from a shell or pipeline.
- **Headless — `headless/`** — `CP-057`: a host program calls the minimal one-call run unit over the core; the shell and the GUI are richer, separate surfaces.
- **GUI — `gui/`** — `CP-038`: draw the plan as a simple graph; the folder also lists the core use cases the browser realizes.
- **Planning — `planning/`** — `CP-031`..`CP-035` live there: see a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, and a text diff of two plan exports.
