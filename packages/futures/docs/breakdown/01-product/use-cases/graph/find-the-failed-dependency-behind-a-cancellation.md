---
id: CP-100
type: capability
title: Find the failed dependency behind a cancellation
summary: From a cancelled step, find the nearest failed dependency by graph relationship without changing anything, crossing declared and returned connections and returning its error or none.
date: 2026-12-18
status: current
---

# Find the failed dependency behind a cancellation

## Purpose

The caller examining a cancelled step uses this capability to find the nearest failed dependency behind it; without it, a cancellation hides which upstream error stopped the work.

---

A step can be cancelled because a dependency failed rather than because the caller stopped it. Given a cancelled step, a caller can ask why and receive the nearest failed dependency behind it by walking graph relationships outward. The walk follows declared connections and recorded returned connections, descends through cancelled dependencies, and skips pending or successful work. A pending result created outside the graph is a leaf: it can itself be the failed dependency, but there are no deeper relationships behind it. The search returns the failure's error unchanged, or reports that no dependency failed; it visits any shared step once, so a chain or diamond is walked without repetition, and it changes nothing.

**The request** is "tell me which dependency failed behind this cancelled step, or that no dependency failed."

**The goal** is a read-only search that returns the nearest failed dependency's error behind a cancelled step, crossing declared and returned relationships, and reports none when no dependency failed.

**The observable outcome** is that a caller can find the nearest failed dependency's error behind a cancelled step, or learn that no dependency failed, without changing anything.

1. A cancelled step whose upstream failed returns the nearest failed dependency's error unchanged.
2. The search crosses declared connections and recorded returned connections, walking outward.
3. A dependency that is itself cancelled is descended through; pending, successful, and non-future values are skipped.
4. A pending result created outside the graph is a leaf that can be the failed dependency itself, but the search does not look behind it; each step is visited once, so a chain or diamond is walked without repetition.
5. When no dependency failed, the search reports none instead of inventing a failure; it reads relationships and outcomes only and changes nothing.

**Where it fits.** Failure propagation to dependents is (Cancel only work that depends on a failure) `CP-076`; resolving returned work is (Resolve returned work to its final value) `CP-067`; reading a cancelled step is (Wait for and inspect a step's own result) `CP-068`; the relationships walked are declared by (Compose steps whose inputs are other steps' results) `CP-094` and shown by (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** The search reports only a failure it finds among dependencies; a step cancelled by the caller, a closed scope, or an evaluation stop reports none, and the caller must distinguish those causes. It does not retry, rerun, record, or rewrite the cancelled step.
