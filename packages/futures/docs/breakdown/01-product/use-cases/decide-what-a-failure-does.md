---
id: CP-076
type: capability
title: Decide what a failure does
summary: A failing step's error reaches the caller unchanged and never as a value, its dependents are cancelled transitively, and independent work continues
date: 2026-12-17
status: current
---

# Decide what a failure does

## Purpose

The caller whose graph contains a step that may fail uses this capability to receive that error unchanged while unrelated work proceeds; without it, a failure can pass as a value or stop work that never depended on it.

---

A step can fail, and the graph must not hide that. The caller needs the error itself, not a stand-in value, and work that does not depend on the failed step must not be thrown away. A step that depends on a failure or a cancellation is cancelled instead of run, so it never borrows the upstream error; that cancellation reaches its own dependents. A caller can ask a cancelled step why it was cancelled: the answer is the nearest upstream failure, or nothing when no dependency failed. The library does not turn a failure into a value, retry it, or decide a verdict; the caller decides what the failure means.

**The request** is "show me which step failed and give me its error, without turning the failure into a value or stopping unrelated work."

**The goal** is a failure that settles one step, reaches the caller as the error the step raised, cancels only downstream dependents, leaves independent steps untouched, and is never converted to a successful value.

**The observable outcome** is that a failing step reports its error on read, the caller receives the same error object, a failure that would otherwise stop the execution path still settles the step instead of hanging, dependents of a failed or cancelled step report cancellation and never run, a cancelled step can name its nearest upstream failure, and steps that do not depend on the failure complete.

1. A step that fails reports that error on read and exposes no successful value.
2. The caller receives the same error object the step raised.
3. A failure that would otherwise escape the execution path still settles the step, so it cannot hang.
4. Dependents of a failed or cancelled step are cancelled transitively, never run, and report cancellation rather than the upstream error.
5. A cancelled step names the nearest upstream failure, or nothing when no dependency failed, and a failure does not cancel or disturb steps that do not depend on it.

**Where it fits.** Producing the failing step is (Evaluate a dependency graph) `CP-066`; failure from returned work is (Forward a pending result from a step) `CP-067`; reading the failure with a time bound is (Bound and inspect a result) `CP-068`; retrying an attempt is (Set retry and time limits on a step) `CP-090`.

**Where it strains.** The library interprets nothing: a step that returns an error object as its value succeeds, because payload and failure are told apart by how they arrive, not by their type. A failure does not cancel independent work, but it also does not wait for that work; the caller still has to read it. A dependent reports cancellation, not the upstream failure. The library records no verdict.
