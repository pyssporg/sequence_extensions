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

- **Gap:** `flow-runner PLAN.json --module MODULE` runs a prepared plan as a batch job and offers no browser surface to an owner who does not write Python.
- **Mechanism, not reason:** graph preview, editable inputs, and per-run plan edits are how that owner inspects and adjusts a run (`INFO-028`).
- **Surface:** the browser discovers flows and nodes, evaluates a flow, starts a job, and streams its events (`/api/discover`, `/api/evaluate`, `/api/execute`, and `/api/jobs/{job_id}/events` in `packages/gui/src/seq_ext_gui/app.py:118-152`).
- **Users:** the campaign owner and the flow author share the one UI; only the author edits the `@node` module, outside the GUI (`INFO-026`).
- **Local:** one user on localhost; no account, remote asset, or telemetry (`REQ-002`).
- **Isolation:** the web process never imports user flow modules; every evaluate and execute runs in a fresh subprocess (`INFO-030`).
- **Non-goals:** not a scheduler, flow-code editor, plotting tool, or service (`INFO-027`).
