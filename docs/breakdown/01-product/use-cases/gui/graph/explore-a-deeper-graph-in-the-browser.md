---
id: CP-053
type: capability
title: Explore a deeper graph in the browser
summary: The browser shows inner nodes, partial markers, and expands a chosen node
date: 2026-12-09
status: current
---

# Explore a deeper graph in the browser

## Purpose

The GUI user deciding whether to trust the preview uses this capability to see inner nodes and expand a chosen one; without it, the drawn graph understates the run.

---

The browser draws the nodes a cheap body creates, several levels deep, marks a blocked or partial inspection, labels provisional values, and lets the operator expand a chosen node on demand.

**The request** is "show me what is inside this node, and let me open one."

**The goal** is to judge the nested fan-out and inspect a specific subtree without spending the run.

**The observable outcome** is inner nodes with identity, parameters, and policy; a blocked or partial node marked; provisional values labeled; a chosen node expands with its children while the rest of the graph is unchanged.

**Where it fits.** It sits after (See the graph before anything runs) `CP-038` and before (Execute a flow and watch it run) `CP-040`; the programmatic views are (Inspect a flow before a run) `CP-045` and (Control what an inspection may execute) `CP-049`.

**Where it strains.** An unresolved expensive dependency hides its subtree, and expanding an expensive node blocks the preview for its duration.
