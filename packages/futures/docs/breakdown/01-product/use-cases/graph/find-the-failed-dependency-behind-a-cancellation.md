---
id: CP-100
type: capability
title: Find the failed dependency behind a cancellation
summary: From a cancelled step, find the nearest failed dependency behind it without changing anything, returning its error or none.
date: 2026-12-18
status: current
---

# Find the failed dependency behind a cancellation

## Purpose

The caller examining a cancelled step uses this capability to find the nearest failed dependency behind it; without it, a cancellation hides which upstream error stopped the work.

---

A step can be cancelled because a dependency failed rather than because the caller stopped it. Given a cancelled step, a caller can ask why and get the nearest failed dependency by walking graph relationships outward, following declared and recorded returned connections, descending through cancelled dependencies, and skipping pending, successful, and non-future values. An outside pending result is a leaf that can itself be the failed dependency; each step is visited once, the error returns unchanged or none is reported, and nothing changes.

**The request** is "tell me which dependency failed behind this cancelled step, or that no dependency failed."

**The goal** is a read-only search returning the nearest failed dependency's error behind a cancelled step, crossing declared and returned relationships, or none when no dependency failed.

**The observable outcome** is that a caller can find the nearest failed dependency's error behind a cancelled step, or learn that no dependency failed, without changing anything.

1. A cancelled step whose upstream failed returns the nearest failed dependency's error unchanged.
2. The search crosses declared connections and recorded returned connections, walking outward.
3. An already-cancelled dependency is descended through; pending, successful, and non-future values are skipped.
4. An outside pending result is a leaf that can itself be the failed dependency with nothing behind it; each step is visited once, so chains and diamonds walk without repetition.
5. When no dependency failed, the search reports none instead of inventing a failure; it reads relationships and outcomes only and changes nothing.

**Where it fits.** Failure propagation is (Cancel only work that depends on a failure) `CP-076`; resolving returned work is (Resolve returned work to its final value) `CP-067`; the relationships walked are declared by (Compose steps whose inputs are other steps' results) `CP-094` and shown by (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** The search reports only a failure it finds among dependencies; a step cancelled by the caller, a closed scope, or an evaluation stop reports none, and the caller must distinguish those causes. It does not retry, rerun, record, or rewrite the cancelled step.
