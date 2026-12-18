---
id: CP-076
type: capability
title: Cancel only work that depends on a failure
summary: A failing step's error reaches the caller unchanged, its dependents are cancelled transitively, independent work continues, and the failure is never converted to a value.
date: 2026-12-18
status: current
---

# Cancel only work that depends on a failure

## Purpose

The caller whose graph contains a step that may fail uses this capability to receive that error unchanged and stop only work that depends on it; without it, a failure can pass as a value or stop work that never depended on it.

---

A step can fail, and the graph must not hide that. The caller needs the error itself, not a stand-in value, and work that does not depend on the failure must not be discarded. A step that depends on a failed or cancelled step is cancelled instead of run; that cancellation reaches its own dependents. A caller can ask a cancelled step why through (Find the failed dependency behind a cancellation) `CP-100`. The library does not turn a failure into a value, retry it, or decide a verdict; the caller decides what the failure means.

**The request** is "show me which step failed and give me its error unchanged, cancel only work that depends on it, and let unrelated work finish."

**The goal** is a failure that settles one step, reaches the caller as the error the step raised, cancels only downstream dependents, leaves independent work untouched, and is never converted into a successful value.

**The observable outcome** is that a caller receives the failing step's error unchanged, dependents report cancellation without running, independent steps complete, and the failure settles the step instead of hanging.

1. A step that fails settles instead of hanging, reports that error on read, exposes no successful value, and reaches the caller as the same error the step raised.
2. Dependents of a failed or cancelled step are cancelled transitively, never run, and report cancellation rather than the upstream error.
3. A failure does not cancel or disturb independent steps, and a cancelled step's cause is found through (Find the failed dependency behind a cancellation) `CP-100`.

**Where it fits.** Producing the failing step is (Evaluate a dependency graph) `CP-066`; failure from returned work is (Resolve returned work to its final value) `CP-067`; reading the failure with a time bound is (Wait for and inspect a step's own result) `CP-068`; asking a cancelled step which dependency failed is (Find the failed dependency behind a cancellation) `CP-100`; retrying an attempt is (Set retry and time limits on a step) `CP-090`; cancelling an evaluation directly is (Cancel an evaluation and its pending work) `CP-097`.

**Where it strains.** The library interprets nothing: a step that returns an error as its value succeeds, because payload and failure are told apart by how they arrive, not by type. A failure does not wait for independent work; the caller still has to read it. A dependent reports cancellation, not the upstream failure. A failure inside a step's returned pending work belongs to evaluation resolution through (Resolve returned work to its final value) `CP-067`, not to the step that returned it. The library records no verdict.
