---
id: INFO-025
type: info
title: Why the GUI exists
summary: A campaign owner who does not write Python runs and inspects a flow locally
date: 2026-11-12
status: current
---

# Why the GUI exists

## Purpose

The campaign owner who does not write Python uses this node to see that the GUI is their own path to run a flow; without it, the GUI reads as an inspection add-on to the CLI.

---

The GUI exists so a campaign owner who does not write Python can run and inspect a flow on their own machine: select a flow module and flow node, set the editable inputs, execute, and read the log as it streams.

- `flow-runner PLAN.json --module MODULE` runs a prepared plan as a batch job and offers no browser surface to an owner who does not write Python.
- Automatically synchronized graphs, selective node resolution, editable inputs, and per-run plan edits are how that owner inspects and adjusts a run (How the GUI relates to the engine and CLI) `INFO-028`.
- The browser discovers flows and nodes, synchronizes a selected flow automatically, resolves a selected node only on explicit request, starts a job, and streams its events (`/api/discover`, `/api/evaluate`, `/api/resolve`, `/api/execute`, and `/api/jobs/{job_id}/events` in `packages/gui/src/seq_ext_gui/app.py:95-181`).
- The campaign owner and the flow author share the one UI; only the author edits the `@node` module, outside the GUI (Who uses the GUI) `INFO-026`.
- One user works on localhost; the GUI has no account, remote asset, or telemetry.
- The web process never imports user flow modules; every plan, resolve, and execute runs in a fresh subprocess.
- The GUI is not a scheduler, flow-code editor, plotting tool, or service (What is out of scope) `INFO-027`.
