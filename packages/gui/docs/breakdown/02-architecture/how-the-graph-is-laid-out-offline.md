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
- `buildGraphView(plan, {inspection})` adapts the real root and all non-root occurrences, root parameters, `edges`, and `returned` relationships. Every real occurrence has a stable identity key (`selectedKey`, `data-node-key`), and provisional markers come only from the `inspection` Map.
- Selection uses the identity key, not the plan id; nodes are keyed by plan id for layout, so gaps in the id sequence are harmless.
- Double-click on a non-root node calls `onResolve(key)`, and pointer selection calls `onSelect(key)`.
- A flow with no nodes renders a plain-root note.
