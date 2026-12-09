---
id: CP-036
type: capability
title: Find and load a flow and its plan
summary: Browse a project, pick a flow module, import or build its plan
date: 2026-11-12
status: current
---

# Find and load a flow and its plan

## Purpose

The operator starting a session uses this capability to browse the real
project files and load one flow module with its plan; without it, no flow or
plan reaches the browser.

---

The operator browses the project, opens one flow module, and imports or builds
its `flow-plan/2` document; the selection area names both.

**The request** is "show me this project's flow modules and plans, and let me
load one module with its plan."

**The goal** is to preview the real project files, not a copy.

**The observable outcome** is that the browser lists folders plus flow modules
and plan documents; the selection area names the chosen module and flow, and
browsing stays inside the configured project root
(How project paths are confined) `INFO-034`.

**Where it fits.** This is the first step of every session, and the input to
the preview (See the graph before anything runs) `CP-038`.

**Where it strains.** A plan written for a different module still imports; the
mismatch shows only at Evaluate as an unknown flow or parameter.
