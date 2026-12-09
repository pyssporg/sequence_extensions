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

The current uses are (Inspect a flow before a run) `CP-045`, (Control what an inspection may execute) `CP-049`, (Re-inspect a flow with new parameters) `CP-051`, (Save an inspection as a baseline) `CP-055`, and the browser (Explore a deeper graph in the browser) `CP-053`.

These uses require none of the following: a resolution log, a cache, or persisted resolved values; a new scheduler, process pool, or parallel resolution; a callable policy that crosses the GUI subprocess border; or a plan-schema bump before a field must round-trip.

Acceptance is the uses above, each demonstrated with a resolved value or an explicitly blocked node. The browser consumer is (Explore a deeper graph in the browser) `CP-053`; (Inspect a flow before a run) `CP-045` is the core capability that (Show nested composite nodes) `IMP-031` predates, and the candidates fold together if the direction is accepted.

Open questions: whether the declaration is `auto_resolve` or `likely_fast`, whether the plan may grant resolution or only restrict it, and whether overview values cross the library border raw or serialized. Without those uses demonstrated, the candidate stays suggested.
