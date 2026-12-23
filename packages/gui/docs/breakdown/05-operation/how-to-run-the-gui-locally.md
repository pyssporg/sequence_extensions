---
id: INFO-042
type: info
title: How to run the GUI locally
summary: One command from the repo root, one URL, choose the project root
date: 2026-11-19
status: current
---

# How to run the GUI locally

## Purpose

The operator starting the GUI uses this leaf to run it locally and reach a sample flow in one sitting; without it, the start command and URL are guesswork.

---

Activate the repo-root `.venv`, run `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`, open `http://127.0.0.1:8765`, then choose `flows.py` and a flow card to build its plan automatically.

- Install with `./setup.sh:1` and `source .venv/bin/activate` from the repo root; the `seq-ext-gui` script ships in the GUI distribution.
- Run `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`; the GUI sample sits beside the GUI package.
- The default URL is `http://127.0.0.1:8765`; `--host` and `--port` change it (How the server is configured) `INFO-039`.
- The **Project root** field opens another directory; a running job must finish first.
- Expand directories in the project file tree, then pick `flows.py` to import the module and discover its cards. Selecting a card creates transient fresh inputs and returns a real v4 root. An `auto_resolve=false` root starts root-only with zero child bodies; enable the flag or double-click that root to expand exploration. To use `plan.json`, open it and press **Import flow plan** to apply its real root and values automatically.
- Change the root `simulations` input and wait for the debounced synchronization to rebuild the fan-out. The current graph stays inspectable and displays edited/unvalidated status until synchronization succeeds. Click a node to edit an unbound parameter, wait for current synchronization, press **Execute**, and read the streamed log.
- Select `inspect_pipeline`, then double-click the real root to expose `expand_branches`; double-click `expand_branches` with the left button to expand it. Pressing Enter on a focused node also resolves it. Resolution updates the same plan and inspection overlay, can execute dependencies and write artifacts, and writes no run log. Select a child node and resolve it to show its provisional resolved value. The node editor's `auto_resolve` checkbox toggles that occurrence's flag in the plan. Only **Execute** writes a run log.
