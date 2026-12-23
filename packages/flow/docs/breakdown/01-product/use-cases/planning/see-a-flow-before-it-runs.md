---
id: CP-031
type: capability
title: See a flow before it runs
summary: Saved root inputs, explicit overrides, and exploration display deterministically; operational views synchronize from current code before fresh work
date: 2026-12-22
status: current
---

# See a flow before it runs

## Purpose

A non-programmer handed a predefined campaign uses this capability to inspect saved intent and exploration before execution; without it, cached display data could be mistaken for what current code will do.

---

A non-programmer asks what a saved plan intends and which composite work was explored. The answer is a deterministic override-and-exploration document. Root inputs and explicit overrides are authoritative; explored returned relationships record prior inspection. Cached occurrences, edges, effective values, and editability are display data only.

**The request** is "show me the saved inputs, overrides, and exploration, then show me what current code does with them."

**The goal** is a clear separation between unvalidated saved display, current-code synchronization, and a fresh executed run.

**The observable outcome** is that strict display restore reproduces saved intent and exploration without executing a step or writing a run record. The display is explicitly unvalidated. Before Resolve, permitted expansion, or Execute, current code recomposes necessary composition and applies explicit overrides with code-wins. Operational exports are synchronized views, not executable effective state, and contain no outcomes.

1. Selected root identity, root inputs, explicit parameter, policy, and automatic-expansion intent, plus explored returned relationships, survive deterministically.
2. Strict display restore invokes no body and preserves the saved document without trusting cached metadata.
3. Current code decides composition and code-wins before any operational expansion; stale saved identities fail instead of executing silently.
4. Manual Resolve executes only required prerequisites without a run record, while Execute recomposes everything fresh with a complete record.
5. Saved and operational views contain no provisional values or outcomes, and ordinary external diff tools can compare their JSON text.

**Where it fits.** What can be tuned is (See the settable inputs of a flow before a run) `CP-086`, choosing a value is (Override an input for one node occurrence) `CP-033`, opening nested work is (Inspect a flow before a run) `CP-045`, and the executed truth is (See what a run did) `CP-024`.

**Where it strains.** Cached display can describe stale or forged code state and never proves current behavior. Current code may reject saved identities or explicit overrides. The product does not infer missing exploration or provide a semantic diff tool.
