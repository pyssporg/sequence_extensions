---
id: INFO-036
type: info
title: Which files make up the package
summary: Module roles under packages/gui/src/seq_ext_gui, tests under packages/gui/tests, packages/gui/docs/gui.md, package-owned config
date: 2026-11-19
status: current
---

# Which files make up the package

## Purpose

The reader locating a module or asset uses this leaf to see which files make up the GUI package; without it, source, tests, examples, and docs are hard to find.

---

The GUI is one import package at `packages/gui/src/seq_ext_gui`, with its tests at `packages/gui/tests`, its examples, and its docs beside it.

- For the core, `contracts` holds the wire models and plan-dict helpers, `schema` validates plans against the engine schema, `engine` calls the engine's headless run API and keeps the GUI's planning policy, and `worker` is the subprocess entry point.
- For the server, `app` defines the endpoints, `jobs` supervises workers, `files` confines browsing, and `cli` starts uvicorn.
- The static files are `index.html`, `styles.css`, `app.js`, `plan.js`, `run.js`, and `graph.js`, with no build output; `plan.js` and `run.js` are pure ES modules and `app.js` is the controller/UI.
- `packages/gui/tests` holds one module per concern — API, engine, files, jobs, schema, static, worker — plus `conftest.py` fixtures.
- `packages/gui/examples/imaginary_flow` ships a browsable flow and plan for the GUI, plus `inspection.py` and `inspect_cli.py` for the selective-resolution and argument-override demo.
- The docs are `packages/gui/docs/gui.md:1` for users and `packages/gui/docs/gui-architecture.md:1` for the wire contract.
- `packages/gui/pyproject.toml:1` declares the GUI distribution, its static data, and the `seq-ext-gui` script; the root `pyproject.toml` holds only workspace-wide pytest, coverage, and ruff configuration.
