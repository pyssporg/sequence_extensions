---
id: CP-105
type: capability
title: Find the origin of a failure
summary: From a node that did not run, find the failed step and error behind its cancellation, or learn that no dependency failure caused it.
date: 2026-12-18
status: current
---

# Find the origin of a failure

## Purpose

The engineer diagnosing a graph after an evaluation uses this capability to find the failure that stopped a node from running; without it, a cancelled node has no visible cause and the failed origin must be traced by hand.

---

A node can be cancelled without running because a dependency failed somewhere upstream. Looking from that node leads to the failed step and its error, through any intermediate cancelled steps; a node stopped directly rather than by a dependency failure has no origin to find. Looking runs nothing and changes nothing.

**The request** is "why did this node not run, and which failure caused it?"

**The goal** is the failed step and error behind a node that did not run, or the knowledge that no dependency failure caused it.

**The observable outcome** is that a caller can trace a node that did not run back to the failed step and error that caused it, including through returned work, without running or changing anything.

1. From a node that did not run, the caller finds the failed step and error that caused its cancellation.
2. Intermediate cancelled steps are passed through; the answer is the step that failed, not a step blocked after it.
3. A node cancelled directly or by the caller reports no failed dependency as its origin.
4. A failure reached through returned work is traced to its origin; an external pending result stays outside the graph.
5. Finding the origin executes nothing, resolves no returned work, schedules nothing, and changes nothing; an origin is available only while the outcome that recorded it is current, and clearing that outcome or changing its inputs removes it.

**Where it fits.** Failure handling and dependent cancellation are (Compose and evaluate a dependency graph) `CP-066`; clearing or changing a step's outcome is (Control re-evaluation of a graph) `CP-092`; reading a step's own outcome is (Run and inspect one step on its own) `CP-093`; inspecting the graph is (Inspect and validate a graph) `CP-088`.

**Where it strains.** The lookup explains a node blocked by a dependency failure; it does not stop work, decide what the failure means, or keep history. Direct cancellation has no failure origin, a still-pending dependency supplies no origin yet, and clearing or invalidating the stored outcome removes its origin.
