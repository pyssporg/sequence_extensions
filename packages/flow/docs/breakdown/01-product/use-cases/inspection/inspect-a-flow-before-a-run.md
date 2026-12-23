---
id: CP-045
type: capability
title: Inspect a flow before a run
summary: Saved overrides and exploration stay unvalidated until current code synchronizes required work, without a run record; Execute always recomputes fresh
date: 2026-12-22
status: current
---

# Inspect a flow before a run

## Purpose

The program author deciding whether to spend a run uses this capability to inspect saved exploration and open only required current work; without it, cached structure could be mistaken for validated behavior.

---

A caller inspects a flow before running it and sees saved root inputs, explicit overrides, and explored composite occurrences. Strict display restore reproduces that saved exploration with zero body calls and remains unvalidated. Cached occurrences, relationships, effective values, and editability are view data only; no inspection values or outcomes enter the document.

Only declared-safe occurrences or one chosen target with its prerequisites open during operational inspection. Before Resolve or permitted automatic expansion, current code recomposes the required composers and applies explicit overrides with code-wins. Changed saved identities fail as stale instead of executing. Every provisional value remains separate from the plan, and no run record is written.

**The request** is "show me the saved exploration, open only the current work I allow, and do not mistake cached metadata for execution authority."

**The goal** is to judge saved intent and required current work without running unopened tasks or producing a run record.

**The observable outcome** is an exact saved display followed, when requested, by a current-code synchronized exploration. Only required prerequisite tasks execute. Their provisional snapshots identify values for inspection without entering the plan. A later Execute recomposes every body and writes a fresh complete record.

1. Strict display restore reproduces saved inputs, explicit overrides, and explored returned relationships with zero body calls and no run record.
2. Cached editability, effective values, and value equality never decide code-wins or execution authority.
3. Current code synchronization precedes operational expansion and validates saved identities; stale identities fail explicitly.
4. Targeted Resolve executes only required prerequisites, and automatic expansion opens only permitted occurrences; provisional values stay outside exported views.
5. Execute always recomposes fresh with a complete log, never reusing inspection values or treating an operational view as executable effective state.

**Where it fits.** Inspecting and validating a declared graph is the futures package's (Inspect and validate a graph) capability; this capability exposes saved flow exploration and required current work. Deterministic plan display is (See a flow before it runs) `CP-031`; the complete record is (Audit a run) `CP-020`.

**Where it strains.** Unopened work stays unknown, and an impure inspected step can differ from its later fresh execution. The declaration is trusted, so the inspector carries the side-effect risk. Saved exploration can be stale and is never a run record or a snapshot of values.
