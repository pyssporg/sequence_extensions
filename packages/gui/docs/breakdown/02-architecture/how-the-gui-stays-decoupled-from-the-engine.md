---
id: INFO-047
type: info
title: How the GUI stays decoupled from the engine
summary: Six distributions in one repo; the GUI is its own distribution behind the umbrella's GUI extra, with a one-way dependency on the public headless run API plus the plan schema
date: 2026-11-19
status: current
---

# How the GUI stays decoupled from the engine

## Purpose

The reader checking the engine border uses this leaf to see why the GUI depends on the engine one way only; without it, the GUI looks entitled to reach into engine internals.

---

One repository ships six distributions, and the dependency runs one way: the GUI imports the engine, never the reverse.

- The umbrella `sequence-extensions-flow` (`packages/umbrella`) installs the four engine distributions and pulls the GUI through its `gui` extra; the engine distributions declare no third-party runtime dependencies.
- `pip install "sequence-extensions-flow[gui]"` adds the GUI, and the base install stays standard-library only.
- `packages/*/src/sequence_extensions` holds the engine sections and runner, and `packages/gui/src/seq_ext_gui` is the GUI, its own distribution.
- The GUI distribution carries `fastapi`, `uvicorn[standard]`, and `jsonschema`; the umbrella's `gui` extra adds that distribution.
- Each distribution carries its own version; the umbrella's `sequence_extensions.__version__` matches the `v*` tag, and `seq_ext_gui` carries its own.
- The interface is the public headless run API — `HeadlessRun`, `HeadlessInspection`, `load_flow_module`, `select_flow`, `require_plan_document`, `run_flow`, `resolve_flow`, `json_safe`, `project_run` — plus `find_nodes`, with the published `flow-plan/4` JSON Schema as the only document model; older versions are rejected as unsupported.
- `run_flow` owns loading, selection, schema gating, construction, overrides, execution, and run projection; `resolve_flow` shares that construction path and returns provisional snapshots without a run log. The GUI keeps fresh discovery-form decoding, request and schema-artifact validation, and form metadata. A complete v4 document carries authoritative inputs, overrides, and exploration plus cached view data; the GUI builds no baseline override diff and adds no wire annotations.
- The engine imports nothing from `seq_ext_gui`; the direction is enforced, not conventional.
