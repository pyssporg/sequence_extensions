---
id: CP-050
type: capability
title: Expand one node on demand
summary: A chosen node resolves and reveals its children without expanding the flow
date: 2026-12-09
status: current
---

# Expand one node on demand

## Purpose

The caller deciding to drill into one node uses this capability to open it
while accepting the wait; without it, arbitrary depth is reachable only by
expanding the whole flow.

---

A caller expands one chosen node on demand, accepting the wait, so depth is
reached incrementally.

**The request** is "open this node even though it is not marked cheap."

**The goal** is to inspect a specific subtree without expanding the whole flow.

**The observable outcome** is that the chosen node resolves and its children
appear while the rest of the graph is unchanged.

**Where it fits.** It fits after
(See nodes created inside a node) `CP-046`; the browser offers the same
action in (Expand a node from the graph) `CP-054`.

**Where it strains.** Expanding an expensive node blocks the overview for
its duration, and no engine capability exists yet.
