---
id: CP-053
type: capability
title: See nested nodes in the graph
summary: The browser shows inner nodes, blocked stops, and truncation before a run
date: 2026-12-09
status: current
---

# See nested nodes in the graph

## Purpose

The GUI user deciding whether to trust the preview uses this capability to see
inner nodes and partial markers in the graph; without it, the drawn graph
understates the run.

---

The browser draws the nodes a cheap node body creates, several levels deep,
while expensive nodes remain single boxes.

**The request** is "show me what is inside this node."

**The goal** is to judge the nested fan-out and its inputs without spending the
run.

**The observable outcome** is inner nodes with identity, parameters, and
policy; a blocked node is marked with its unresolved dependency; a truncated
expansion is marked incomplete; provisional values are labeled.

**Where it fits.** It sits after (See the graph before anything runs) `CP-038`
and before (Execute a flow and watch it run) `CP-040`; the programmatic view
is (See nodes created inside a node) `CP-046`.

**Where it strains.** An unresolved expensive dependency hides its subtree, and
no engine capability exists yet.
