---
id: INFO-036
type: info
title: Which files make up the package
summary: Module roles under packages/gui/src/seq_ext_gui, tests under packages/gui/tests, packages/gui/docs/gui.md, package-owned config
date: 2026-11-19
status: current
---

# Which files make up the package

The GUI is one import package at `packages/gui/src/seq_ext_gui`, with its tests at `packages/gui/tests`, its examples, and its docs beside it.

- **Core:** `contracts` holds the wire models and plan-dict helpers, `schema` validates plans against the engine schema, `engine` calls the engine's headless run API and keeps the GUI's planning policy, `worker` is the subprocess entry point.
- **Server:** `app` defines the endpoints, `jobs` supervises workers, `files` confines browsing, `cli` starts uvicorn.
- **Static:** `index.html`, `app.js`, `graph.js`, `styles.css`; no build output.
- **Tests:** `packages/gui/tests` holds one module per concern — API, engine, files, jobs, schema, static, worker — plus `conftest.py` fixtures.
- **Examples:** `packages/gui/examples/imaginary_flow` ships a browsable flow and plan for the GUI.
- **Docs:** `packages/gui/docs/gui.md` for users and `packages/gui/docs/gui-architecture.md` for the wire contract.
- **Packaging:** `packages/gui/pyproject.toml` declares the GUI distribution, its static data, and the `seq-ext-gui` script; the root `pyproject.toml` holds only workspace-wide pytest, coverage, and ruff configuration.
