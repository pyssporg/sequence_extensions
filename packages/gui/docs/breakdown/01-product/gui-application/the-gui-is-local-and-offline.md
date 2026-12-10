---
id: REQ-002
type: requirement
title: The GUI is local and offline
summary: Localhost only, no remote assets, no telemetry
date: 2026-11-12
status: current
---

# The GUI is local and offline

## Purpose

The operator who must run the GUI on an offline machine uses this requirement to know nothing leaves it; without it, flow code could leave without a trace.

---

The GUI works on a machine with no network access: every asset comes from the machine itself, no telemetry or flow data is sent out, and flow code and parameters never leave the machine.

- Flow definitions are project-internal, and an air-gapped operator still needs the full UI.
- A remote asset, an outbound call from the page, or flow data leaving the machine violates the requirement.
- The page makes no external request, and the tool starts from one explicit local command.
