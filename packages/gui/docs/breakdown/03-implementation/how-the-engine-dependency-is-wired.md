---
id: INFO-041
type: info
title: How the engine dependency is wired
summary: Editable install of the six workspace packages; the GUI is a sibling distribution pulled by the umbrella's gui extra, schema from the installed engine
date: 2026-11-19
status: current
---

# How the engine dependency is wired

## Purpose

The reader checking packaging and the engine border uses this leaf to see how the GUI distribution and schema are wired; without it, the dependency could be installed from the wrong source.

---

The GUI is its own distribution, pulled in by the umbrella's `gui` extra alongside the editable engine packages.

- From the repo root, `./setup.sh:1` installs all six packages editable and the dev tools into one `.venv`.
- The umbrella's `gui` extra adds `sequence-extensions-gui`; the GUI distribution itself carries `fastapi`, `uvicorn[standard]`, and `jsonschema`.
- Each distribution carries its own version; the umbrella's dependencies and extras pin the matching versions.
- The installed engine ships `flow-plan-4.schema.json` under `packages/flow/src/sequence_extensions/schemas/`; the GUI loads only that current artifact. Older versions are rejected as unsupported.
- The tests workflow installs all six packages editable and runs an engine job and a GUI job.
