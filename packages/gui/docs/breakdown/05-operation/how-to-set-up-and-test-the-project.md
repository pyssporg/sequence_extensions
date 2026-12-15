---
id: INFO-043
type: info
title: How to set up and test the project
summary: From the repo root, one .venv via ./setup.sh, the engine and GUI test commands, ruff
date: 2026-11-19
status: current
---

# How to set up and test the project

From the repo root, create one `.venv` with `./setup.sh`, then run the engine suite, the GUI suite, and ruff.

- **Venv:** `./setup.sh` creates `.venv` inside the repo root and installs all six packages editable.
- **Install:** `./setup.sh` installs the engine, the runner, the GUI, and the dev tools; the manual equivalent is `pip install -e packages/ext -e packages/futures -e packages/flow -e packages/runner -e packages/gui -e packages/umbrella`.
- **Engine:** the engine is part of this repo; no sibling checkout and no path outside it (`INFO-041`).
- **Test:** `pytest tests packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests` runs the engine suite; `pytest packages/gui/tests` runs the GUI suite.
- **Lint:** `ruff check packages tests` from the repo root covers every package.
