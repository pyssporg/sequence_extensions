---
id: INFO-043
type: info
title: How to set up and test the project
summary: From the repo root, one .venv via ./setup.sh, the engine and GUI test commands, ruff
date: 2026-11-19
status: current
---

# How to set up and test the project

## Purpose

The contributor setting up the repository uses this leaf to create the environment and run the test and lint commands; without it, they may test against the wrong install.

---

From the repo root, create one `.venv` with `./setup.sh:1`, then run the engine suite, the GUI suite, and ruff.

- `./setup.sh:1` creates `.venv` inside the repo root and installs all six packages editable.
- `./setup.sh:1` installs the engine, the runner, the GUI, and the dev tools; the manual equivalent is `pip install -e packages/ext -e packages/futures -e packages/flow -e packages/runner -e packages/gui -e packages/umbrella`.
- The engine is part of this repo; there is no sibling checkout and no path outside it (How the engine dependency is wired) `INFO-041`.
- `pytest tests packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests` runs the engine suite, and `pytest packages/gui/tests` runs the GUI suite.
- `ruff check packages tests` from the repo root covers every package.
