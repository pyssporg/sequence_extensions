---
id: CP-038
type: capability
title: See the plan as a simple graph
summary: Draw the plan as a simple graph without inspecting inner fan-out
date: 2026-12-10
status: current
---

# See the plan as a simple graph

## Purpose

The operator deciding whether to run a flow uses this capability to read the plan as a simple graph; without it, the preview is a list of parameters rather than a shape.

---

The browser draws the plan as a simple graph: one box per plan node, its links, parameters, and effective policy. It shows the plan that (See a flow before it runs) `CP-031` defines; this leaf owns only the presentation. It does not show fan-out created inside a node body, which is (Inspect a flow before a run) `CP-045`.

**The request** is "show me the plan as a graph."

**The goal** is to read the plan's shape and inputs quickly.

**The observable outcome** is a top-to-bottom graph with one box per plan node; no submitted node body runs, and inner fan-out is absent.

**Where it fits.** It sits after loading and selecting a flow in the GUI; the plan capability is (See a flow before it runs) `CP-031`, and the deeper inspection is (Inspect a flow before a run) `CP-045`.

**Where it strains.** The graph stops at the plan; fan-out inside a node body stays invisible, and the layout is offline (The GUI is local and offline) `REQ-002`.
