---
id: INFO-035
type: info
title: How the graph is laid out offline
summary: Layered SVG computed in the browser, no CDN
date: 2026-11-12
status: current
---

# How the graph is laid out offline

## Purpose

The reader maintaining the preview uses this leaf to see how the graph is laid out without a network or layout library; without it, offline rendering looks dependent on external assets.

---

The browser computes a layered SVG layout itself, with no third-party layout library and no network access.

- A node's layer is its longest dependency chain; dependencies sit at the top and dependents below.
- Each layer is one row, sorted by numeric id and centred.
- Pointer drag and wheel transform one `.viewport` group for pan and zoom.
- Each node group carries `data-node-id`, used to highlight and select it.
- Nodes are keyed by plan id, so gaps in the id sequence are harmless.
- A flow with no nodes renders a plain-root note.
