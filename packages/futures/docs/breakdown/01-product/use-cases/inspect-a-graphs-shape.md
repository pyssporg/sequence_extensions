---
id: CP-088
type: capability
title: Inspect a graph's shape and connections
summary: See a built graph's steps, order, connections, and roots as readable text and structured data before anything runs, and see resolved inner work and its connection after a step hands one back
date: 2026-12-17
status: current
---

# Inspect a graph's shape and connections

## Purpose

The engineer building tooling around a graph uses this capability to see its steps and connections before anything runs and again after returned work appears; without it, inspection means running the graph or re-deriving its wiring by hand.

---

A caller may hold a built graph and need to know what is in it — its steps, their order, its connections, and its roots — for a preview, a pre-flight check, or a layout. The view must come without starting work. When the caller explicitly resolves an outer step, without resolving unrelated downstream steps, and that step hands back an inner graph, a fresh view must show the resolved inner graph and its connection alongside declared connections. Both readable text and structured data are observable outcomes.

**The request** is "show me this graph's steps and connections without running it, and show me the resolved inner graph once I resolve an outer step that returns one."

**The goal** is a read-only view that names every reachable step, reports steps in evaluation order, lists each connection, reports roots, starts nothing, and reflects resolved inner work after the caller resolves its outer step.

**The observable outcome** is that a static view of a built graph reports its steps in order, its connections, and its roots as readable text and as structured data; viewing executes no step and starts no evaluation; pending results created outside the graph never appear as steps; resolving an outer step on its own runs that step and its prerequisites once while leaving unrelated downstream dependents unstarted, and once it returns an inner graph a fresh view includes the inner graph and its returned connection alongside declared connections; steps with duplicate names stay distinguishable; and a cyclic graph fails visibly.

1. A built graph reports every reachable step, in evaluation order, its declared connections, and its roots, both as readable text and as structured data.
2. Viewing executes no step and starts no evaluation; a view taken before any handoff has no returned connection.
3. A pending result created outside the graph does not appear as a step.
4. The caller can explicitly resolve an outer step without resolving unrelated downstream steps; a fresh view then shows the inner graph and its returned connection alongside declared connections, and duplicate names remain distinguishable.
5. A cyclic graph fails visibly instead of rendering or looping forever.

**Where it fits.** Building the graph being inspected is (Evaluate a dependency graph) `CP-066`; a step handing back a pending result is (Forward a pending result from a step) `CP-067`; changing an input is (Change or reset one input of a built step) `CP-091`; re-running only affected steps is (Re-evaluate only the changed step and its dependents) `CP-092`.

**Where it strains.** The view is read-only of what the graph has produced so far: it never resolves an outer step itself, and a returned connection is unknowable until the caller resolves that outer step and it returns the inner graph. Pending results created outside the graph stay invisible by design. The view is not a live watch; take another one to see more. A cyclic graph fails the view rather than rendering.
