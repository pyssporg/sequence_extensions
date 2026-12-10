---
id: INFO-047
type: info
title: How the GUI stays decoupled from the engine
summary: Six distributions in one repo; the GUI is its own distribution behind the umbrella's GUI extra, with a one-way dependency on the public headless run API plus the plan schema
date: 2026-11-19
status: current
---

# How the GUI stays decoupled from the engine

One repository ships six distributions, and the dependency runs one way: the GUI imports the engine, never the reverse.

- **Six distributions:** the umbrella `sequence-extensions-flow` (`packages/umbrella`) installs the four engine distributions and pulls the GUI through its `gui` extra; the engine distributions declare no third-party runtime dependencies.
- **Install:** `pip install "sequence-extensions-flow[gui]"` adds the GUI; the base install stays standard-library only.
- **Import packages:** `packages/*/src/sequence_extensions` holds the engine sections and runner; `packages/gui/src/seq_ext_gui` is the GUI, its own distribution.
- **GUI deps:** the GUI distribution carries `fastapi`, `uvicorn[standard]`, and `jsonschema`; the umbrella's `gui` extra adds that distribution.
- **Versions:** each distribution carries its own version; the umbrella's `sequence_extensions.__version__` matches the `v*` tag, and `seq_ext_gui` carries its own.
- **Interface:** the public headless run API — `HeadlessRun`, `load_flow_module`, `select_flow`, `require_plan_document`, `run_flow` — plus `find_nodes`, `apply_override`, `RunOptions`, `NodeFunction`, `PLAN_SCHEMA`, `jsonable`, and `NodePolicy`/`plan_schema` for schema defaults, with the published `flow-plan/2` JSON Schema (`INFO-049`).
- **Boundary:** `run_flow` owns loading, selection, the schema gate, planning and overrides, execution, and run projection; the GUI keeps root-seed validation, override warnings, wire annotation, and schema-artifact validation.
- **Direction:** the engine imports nothing from `seq_ext_gui`; the direction is enforced, not conventional.
