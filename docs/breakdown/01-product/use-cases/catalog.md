---
id: INFO-010
type: info
title: Use cases
summary: The use-case catalog — execution CP-016..CP-030 under core/execution/, inspection CP-045, CP-049, CP-051, CP-055 under core/inspection/, workflow CP-036..CP-044 under gui/workflow/, graph CP-053 under gui/graph/; CP-031..CP-035 under planning/
date: 2026-10-14
status: current
---

# Use cases

Each leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, and where it fits; execution leaves also cite their evidence from the test suite.

- **Execution — `core/execution/`** — `CP-016`..`CP-030`: authoring in Python, concurrency and its bound, DAG ordering, retry and timeout, audit, parameters outside code, embedding, the shell path, byte-stable logs, composite nodes.
- **Inspection — `core/inspection/`** — `CP-045`, `CP-049`, `CP-051`, `CP-055`: inspect a flow before a run, control what an inspection may execute, re-inspect with new parameters, and save an inspection as a baseline.
- **Workflow — `gui/workflow/`** — `CP-036`..`CP-044`: browse and load a plan, pick the target function, see the graph first, edit inputs and parameters, run and follow the log, cancel, read a failure, export the plan, switch project root.
- **Graph — `gui/graph/`** — `CP-053`: explore a deeper graph in the browser.
- **Planning — `planning/`** — `CP-031`..`CP-035` live there: see a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, a plan diff.
