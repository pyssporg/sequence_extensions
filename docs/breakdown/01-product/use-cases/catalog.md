---
id: INFO-010
type: info
title: Use cases
summary: The use-case catalog — execution CP-016..CP-030 under core/execution/, inspection CP-045..CP-052 under core/inspection/, workflow CP-036..CP-044 under gui/workflow/, graph CP-053..CP-054 under gui/graph/; CP-031..CP-035 under planning/
date: 2026-10-14
status: current
---

# Use cases

Each leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, and where it fits; execution leaves also cite their evidence from the test suite.

- **Execution — `core/execution/`** — `CP-016`..`CP-030`: authoring in Python, concurrency and its bound, DAG ordering, retry and timeout, audit, parameters outside code, embedding, the shell path, byte-stable logs, composite nodes.
- **Inspection — `core/inspection/`** — `CP-045`..`CP-052`: inspect a flow before a run, see nodes created inside a node, see where the overview is blocked, treat overview values as provisional, declare a node safe to resolve, expand one node on demand, re-resolve with new parameters, and bound an expansion.
- **Workflow — `gui/workflow/`** — `CP-036`..`CP-044`: browse and load a plan, pick the target function, see the graph first, edit inputs and parameters, run and follow the log, cancel, read a failure, export the plan, switch project root.
- **Graph — `gui/graph/`** — `CP-053`..`CP-054`: see nested nodes in the graph, expand a node from the graph.
- **Planning — `planning/`** — `CP-031`..`CP-035` live there: see a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, a plan diff.
