---
id: CP-076
type: capability
title: Cancel only work that depends on a failure
summary: A failing step's error reaches the caller unchanged, only its dependents are cancelled, independent work continues, and failure is never a value.
date: 2026-12-18
status: current
---

# Cancel only work that depends on a failure

## Purpose

The caller whose graph contains a step that may fail uses this capability to receive that error unchanged and stop only work that depends on it; without it, a failure can pass as a value or stop work that never depended on it.

---

A step can fail, and the graph must not hide that: the caller needs the error itself, not a stand-in value, and independent work must not be discarded. A step depending on a failed or cancelled step is cancelled transitively and never runs; a caller can ask why through (Find the failed dependency behind a cancellation) `CP-100`. The library does not turn failure into a value, retry it, or decide a verdict; the caller decides what the failure means.

**The request** is "show me which step failed and give me its error unchanged, cancel only work that depends on it, and let unrelated work finish."

**The goal** is a failure settling one step, reaching the caller as its raised error, cancelling only downstream dependents, and never converted to a value.

**The observable outcome** is that a caller receives the failing step's error unchanged, dependents report cancellation without running, independent steps complete, and the failure settles instead of hanging.

1. A failing step settles instead of hanging, reports its error on read, exposes no successful value, and reaches the caller as the same error it raised.
2. Dependents of a failed or cancelled step are cancelled transitively, never run, and report cancellation rather than the upstream error.
3. A failure does not cancel or disturb independent steps; a cancelled step's cause is found through (Find the failed dependency behind a cancellation) `CP-100`.

**Where it fits.** Producing the failing step is (Evaluate a dependency graph) `CP-066`; failure from returned work is (Resolve returned work to its final value) `CP-067`; reading the failure with a time bound is (Wait for and inspect a step's own result) `CP-068`; asking a cancelled step which dependency failed is (Find the failed dependency behind a cancellation) `CP-100`; cancelling an evaluation directly is (Cancel an evaluation and its pending work) `CP-097`.

**Where it strains.** The library interprets nothing: a step returning an error as its value succeeds, because payload and failure are told apart by how they arrive, not by type. A failure does not wait for independent work; the caller must still read it, and a dependent reports cancellation, not the upstream failure. A failure inside returned pending work belongs to evaluation resolution through (Resolve returned work to its final value) `CP-067`, not the returning step. The library records no verdict.
