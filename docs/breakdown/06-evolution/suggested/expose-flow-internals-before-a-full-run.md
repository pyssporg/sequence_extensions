---
id: IMP-038
type: imp
title: Expose flow internals before a full run
summary: Use cases for resolving cheap nodes without running the expensive ones
date: 2026-12-09
status: suggested
---

# Expose flow internals before a full run

## Purpose

The author deciding whether to build selective resolution uses this node to weigh the uses that need it; without it, the capability is scoped from mechanism instead of need.

---

A flow's graph understates the run because node bodies create nodes at runtime. The product needs are the use-cases; the mechanism is not settled.

The must-have uses are (Inspect a flow before a run) `CP-045`, (See nodes created inside a node) `CP-046`, (See where the overview is blocked) `CP-047`, (Treat overview values as provisional) `CP-048`, and (Declare a node safe to resolve) `CP-049`. The should-have uses are (Expand one node on demand) `CP-050`, (Re-resolve a flow with new parameters) `CP-051`, and (Bound a flow expansion) `CP-052`.

These uses require none of the following: a resolution log, a cache, or persisted resolved values; a new scheduler, process pool, or parallel resolution; a callable policy that crosses the GUI subprocess border; or a plan-schema bump before a field must round-trip.

Acceptance is the five must-have uses, each demonstrated with a resolved value or an explicitly blocked node. The browser consumers are (See nested nodes in the graph) `CP-053` and (Expand a node from the graph) `CP-054`; (See nodes created inside a node) `CP-046` is the core capability that (Show nested composite nodes) `IMP-031` predates, and the candidates fold together if the direction is accepted.

Open questions: whether the declaration is `auto_resolve` or `likely_fast`, whether the plan may grant resolution or only restrict it, and whether overview values cross the library border raw or serialized. Without the five must-have uses demonstrated, the candidate stays suggested.
