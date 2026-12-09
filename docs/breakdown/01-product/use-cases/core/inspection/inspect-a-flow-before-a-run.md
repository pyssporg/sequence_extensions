---
id: CP-045
type: capability
title: Inspect a flow before a run
summary: Reachable structure, nested nodes, cheap values, and the blocked frontier before a run
date: 2026-12-09
status: current
---

# Inspect a flow before a run

## Purpose

The program author deciding whether to spend a run uses this capability to see the flow's shape, nested nodes, and cheap values first; without it, the decision rests on the root graph alone.

---

A program inspects a flow before it runs and receives the reachable structure, the nodes created inside cheap bodies several levels deep, and their values; the inspection stops at an unresolved expensive node and labels every value provisional.

**The request** is "show me what this flow does before I spend a run."

**The goal** is to judge shape, nested fan-out, and cheap values without executing the expensive nodes or writing a run log.

**The observable outcome** is the expanded graph plus values several levels deep; a blocked node names its unresolved dependency with no invented value; a later run recomputes every value.

**Where it fits.** It is used before a run; the construct-only graph is (See the graph before anything runs) `CP-038`, what the inspection may execute is (Control what an inspection may execute) `CP-049`, and the browser view is (Explore a deeper graph in the browser) `CP-053`.

**Where it strains.** An unresolved expensive dependency hides its subtree, and an impure node can differ from the later run.
