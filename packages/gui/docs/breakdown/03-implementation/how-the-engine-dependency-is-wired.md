---
id: INFO-041
type: info
title: How the engine dependency is wired
summary: Editable install of the six workspace packages; the GUI is a sibling distribution pulled by the umbrella's gui extra, schema from the installed engine
date: 2026-11-19
status: current
---

# How the engine dependency is wired

The GUI is its own distribution, pulled in by the umbrella's `gui` extra alongside the editable engine packages.

- **Development:** from the repo root, `./setup.sh` installs all six packages editable and the dev tools into one `.venv`.
- **Extra:** the umbrella's `gui` extra adds `sequence-extensions-gui`; the GUI distribution itself carries `fastapi`, `uvicorn[standard]`, and `jsonschema`.
- **Versions:** each distribution carries its own version; the umbrella's dependencies and extras pin the matching versions.
- **Schema source:** the installed engine ships `packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json`; the GUI reads that artifact only (`INFO-049`).
- **CI:** the tests workflow installs all six packages editable and runs an engine job and a GUI job (`TEST-003`).
