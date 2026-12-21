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

Activate the repo-root `.venv`, run `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`, open `http://127.0.0.1:8765`, then choose `flows.py` and select a flow card to auto-build its plan.

- Install with `./setup.sh:1` and `source .venv/bin/activate` from the repo root; the `seq-ext-gui` script ships in the GUI distribution.
- Run `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`; the GUI sample sits beside the GUI package.
- The default URL is `http://127.0.0.1:8765`; `--host` and `--port` change it (How the server is configured) `INFO-039`.
- The **Project root** field opens another directory; a running job must finish first.
- Expand directories in the project file tree, then pick `flows.py`; selecting a flow card builds its root plan and auto-plans. With `flows.py` selected, clicking `plan.json` imports the committed defaults and auto-plans `pipeline`.
- Change the root `simulations` input; the plan auto-replans to rebuild the fan-out. Click a node to edit an unbound parameter, press **Execute**, and read the streamed log.
- Select `inspect_pipeline`; it auto-plans to show the `expand_branches` frontier, then press **Resolve node** or double-click `expand_branches` with the left button to expand it; select a child node and resolve it to show its provisional resolved value without writing a run log. The node editor's `auto_resolve` checkbox toggles that occurrence's flag in the plan. Only **Execute** writes a run log.
- From the repo root, run `.venv/bin/python packages/gui/examples/imaginary_flow/inspect_cli.py --out-dir /tmp/imp` to print the selective-resolution and argument-override facts; the default out dir is the sample `_out`.
