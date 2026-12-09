---
id: CP-045
type: capability
title: Inspect a flow before a run
summary: Reachable structure and cheap-node values before spending a run
date: 2026-12-09
status: current
---

# Inspect a flow before a run

## Purpose

The program author deciding whether to spend a run uses this capability to see
the flow's shape and cheap values first; without it, the decision rests on the
root graph alone.

---

A program asks for an overview before it runs the flow and receives the
reachable structure plus the values of nodes that are safe to resolve.

**The request** is "show me what this flow does before I spend a run."

**The goal** is to judge shape, fan-out, and cheap values without executing the
expensive nodes.

**The observable outcome** is the expanded graph plus resolved values, with an
explicit stop where resolution is blocked.

**Where it fits.** It is used before a run; the construct-only graph is (See the
graph before anything runs) `CP-038`, the nested expansion is (See nodes created
inside a node) `CP-046`, and the browser view is (See nested nodes in the graph)
`CP-053`.

**Where it strains.** A node behind an unresolved expensive dependency cannot be
shown, and no engine capability exists yet.
