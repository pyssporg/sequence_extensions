---
id: CP-052
type: capability
title: Bound a flow expansion
summary: A wide or deep overview stops at a budget and reports truncation
date: 2026-12-09
status: current
---

# Bound a flow expansion

## Purpose

The caller protecting an overview uses this capability to cap a wide or
deep expansion; without it, an overview can spend unbounded work before any
run starts.

---

A wide or deep expansion stops at a node or depth budget and reports that
the overview is truncated.

**The request** is "do not let this overview explode."

**The goal** is to bound the cost of an overview.

**The observable outcome** is that the overview stops at the budget and
marks itself incomplete.

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045` and
(See nodes created inside a node) `CP-046`.

**Where it strains.** A truncation hides the remaining graph, and no engine
capability exists yet.
