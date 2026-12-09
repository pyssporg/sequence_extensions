---
id: CP-046
type: capability
title: See nodes created inside a node
summary: Inner nodes and their links appear before the expensive nodes run
date: 2026-12-09
status: current
---

# See nodes created inside a node

## Purpose

The caller deciding whether to trust an overview uses this capability to see
the nodes a cheap body creates; without it, the graph understates the run.

---

A caller sees the nodes a cheap node body creates, several levels deep, while
expensive nodes remain unexecuted.

**The request** is "show me what is inside this node."

**The goal** is to judge the nested fan-out and its inputs without spending the
run.

**The observable outcome** is inner nodes with their identity, parameters,
and policy, while expensive nodes remain single boxes.

**Where it fits.** It fits after
(See the graph before anything runs) `CP-038`, before
(Execute a flow and watch it run) `CP-040`, alongside
(Inspect a flow before a run) `CP-045`; the browser renders the same
expansion in (See nested nodes in the graph) `CP-053`.

**Where it strains.** An unresolved expensive dependency hides its subtree,
and no engine capability exists yet.
