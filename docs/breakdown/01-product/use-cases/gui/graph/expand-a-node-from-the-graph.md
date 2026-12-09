---
id: CP-054
type: capability
title: Expand a node from the graph
summary: The browser opens one chosen node and shows its children
date: 2026-12-09
status: current
---

# Expand a node from the graph

## Purpose

The GUI user deciding to drill into one node uses this capability to expand it
from the graph; without it, arbitrary depth is reachable only by expanding the
whole flow.

---

The operator expands one chosen node in the browser, accepting the wait, so
depth is reached incrementally.

**The request** is "open this node even though it is not marked cheap."

**The goal** is to inspect a specific subtree without expanding the whole flow.

**The observable outcome** is that the chosen node resolves and its children
are drawn while the rest of the graph is unchanged.

**Where it fits.** It sits after (See nested nodes in the graph) `CP-053`; the
programmatic equivalent is (Expand one node on demand) `CP-050`.

**Where it strains.** Expanding an expensive node blocks the preview for its
duration, and no engine capability exists yet.
