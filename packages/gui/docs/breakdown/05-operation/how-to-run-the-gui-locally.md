---
id: INFO-042
type: info
title: How to run the GUI locally
summary: One command from the repo root, one URL, choose the project root
date: 2026-11-19
status: current
---

# How to run the GUI locally

Activate the repo-root `.venv`, run `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`, open `http://127.0.0.1:8765`, then choose `flows.py` and `plan.json`.

- **Install:** `./setup.sh` and `source .venv/bin/activate` from the repo root; the `seq-ext-gui` script ships in the GUI distribution.
- **Run:** `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`; the GUI sample sits beside the GUI package.
- **URL:** `http://127.0.0.1:8765` by default; `--host` and `--port` change it (`INFO-039`).
- **Root:** the **Project root** field opens another directory; a running job must finish first.
- **Select:** expand directories in the project file tree, then pick `flows.py` and `plan.json`; clicking the JSON imports it and selects `pipeline`, the flow the plan was built from, and Evaluate fills the graph.
- **Inspect:** click a node to edit an unbound parameter, press Execute, and read the streamed log.
