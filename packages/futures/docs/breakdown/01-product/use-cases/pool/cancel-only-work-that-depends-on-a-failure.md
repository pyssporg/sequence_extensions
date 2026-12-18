---
id: CP-076
type: capability
title: Cancel only work that depends on a failure
summary: A failure reaches the caller unchanged, only its dependents are cancelled and never run, and independent work continues.
date: 2026-12-18
status: current
---

# Cancel only work that depends on a failure

## Purpose

The caller whose graph contains a step that may fail uses this capability to receive that error unchanged and stop only work that depends on it; without it, a failure can pass as a value or stop work that never depended on it.

---

A step can fail, and the graph must not hide that: the caller needs the error itself, and independent work must not be discarded. A step depending on a failed or cancelled step is cancelled transitively and never runs.

**The request** is "give me the failing step's error unchanged, cancel only work that depends on it, and let unrelated work finish."

**The goal** is a failure settling one step and reaching the caller as its raised error, only downstream dependents cancelled, and independent work continuing.

**The observable outcome** is that a caller receives the failing step's error unchanged, sees dependents report cancellation without running, and sees independent work complete.

1. A failing step settles instead of hanging, reaches the caller as the same error it raised, and exposes no successful value.
2. Dependents of a failed or cancelled step are cancelled transitively, never run, and report cancellation rather than the upstream error.
3. A failure does not cancel or disturb independent work, which continues to completion.
4. The library turns no failure into a value, decides no verdict, and keeps no run record.

**Where it fits.** Producing the failing step is (Evaluate a dependency graph) `CP-066`; finding the origin of a failure is (Find the origin of a failure) `CP-105`; reading a failure with a time bound is (Wait for and inspect a step's own result) `CP-068`; cancelling an evaluation directly is (Cancel an evaluation and its pending work) `CP-097`; seeing the relationships walked is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** The library interprets nothing: a step returning an error as its value succeeds, because payload and failure are told apart by how they arrive, not by type. A failure does not wait for independent work, and the caller must still read it. A failure inside returned pending work surfaces through evaluation (Evaluate a dependency graph) `CP-066`, not the returning step. Finding which failure caused a dependent's cancellation is separate through (Find the origin of a failure) `CP-105`.
