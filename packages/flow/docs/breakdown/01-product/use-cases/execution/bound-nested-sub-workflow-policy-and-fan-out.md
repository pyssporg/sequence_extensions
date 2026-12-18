---
id: CP-080
type: capability
title: Apply policy once to a reusable sub-workflow
summary: Retry and time limit set on a reused sub-workflow cover its whole subtree, and fan-out inside it still works at a concurrency limit of one
date: 2026-12-15
status: current
---

# Apply policy once to a reusable sub-workflow

## Purpose

The team applying retry or time-limit policy to a reused sub-workflow uses this capability to cover
its whole subtree without repeating the policy on each inner step; without it, nested policy is
duplicated or fan-out fails at low concurrency.

---

Retry and time-limit policy declared on a reused sub-workflow covers its whole subtree, and fan-out from inside that sub-workflow works even at a concurrency limit of one. The team sets the policy once on the sub-workflow instead of on every inner step.

**The request** is "apply retry and time-limit policy once for the whole sub-workflow and let it fan out."

**The goal** is subtree-wide policy without repeating it per inner step, while fan-out inside the sub-workflow keeps working.

**The observable outcome** is that a retry on the sub-workflow reruns the subtree as a new attempt of the sub-workflow, each attempt's time limit bounds the whole subtree, and a failure is recorded once for the sub-workflow and once for the failing child. Fan-out inside the reused sub-workflow works at a concurrency limit of one. A time limit that expires may discard late records from the abandoned subtree.

1. Retrying the sub-workflow reruns its subtree as a new attempt of the sub-workflow rather than retrying one inner step.
2. A time limit on the sub-workflow bounds the whole subtree, and its expiry stops the abandoned subtree.
3. A failure is recorded once for the sub-workflow and once for the failing child.
4. Fan-out inside the reused sub-workflow works at a concurrency limit of one.
5. Work that runs on another core cannot itself start nested work; that fan-out must be started in the parent, and a time limit may discard late records from an abandoned subtree.

**Where it fits.** The composition capability is (Reuse a sub-workflow as one step) `CP-030`; byte stability of nested fan-out is (Keep a run log byte-stable for reference storage) `CP-029`.

**Where it strains.** Work that runs on another core cannot itself start nested work, so that fan-out must be built in the parent; a time limit may discard the abandoned subtree's records.
