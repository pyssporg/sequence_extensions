---
id: CP-095
type: capability
title: Return exactly what the step produced
summary: A step's own result is exactly what its body returned, including a pending result, with no implicit resolution, scheduling, or waiting.
date: 2026-12-18
status: current
---

# Return exactly what the step produced

## Purpose

The caller relying on a step's value uses this capability to get exactly what the step produced; without it, a returned pending result can be mistaken for its resolved value or silently replaced.

---

A step's result is what its body returned, no more and no less. A plain return is the step's result. When a body returns a pending result, the step's result is that pending result itself; the step does not wait for it, resolve it, schedule it, or replace it with its eventual value. A failure still settles the step as a failure, not a value. Resolving returned work belongs to (Resolve returned work to its final value) `CP-067`, which acts when an evaluation resolves that work; standalone execution does not resolve or schedule it.

**The request** is "give me exactly what this step returned, even when it is a pending result."

**The goal** is the step's own result stored exactly as its body produced it, with no implicit resolution or scheduling of returned pending work.

**The observable outcome** is that a caller reading the step's own result gets exactly what its body returned — a plain value unchanged, a pending result as itself, or a failure as failure — and returning pending work starts nothing and waits for nothing.

1. A step that returns a plain value reports that value when its own result is read.
2. A step that returns a pending result reports that pending result as its own result; it is never flattened into the work's eventual value.
3. Returning a pending result does not start, schedule, wait for, or resolve that work; the step settles once its body returns.
4. A step that fails reports its failure, not a value, and a returned pending result that later fails does not change the step's own successful result.

**Where it fits.** Reading a step's own result is (Wait for and inspect a step's own result) `CP-068`; running one step alone is (Run one step on its own) `CP-093`; resolving returned work is (Resolve returned work to its final value) `CP-067`; composing inputs is (Compose steps whose inputs are other steps' results) `CP-094`; inspecting recorded returned connections is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Exactness means a caller that wants the inner value must read the returned pending result or let a graph evaluation resolve it through (Resolve returned work to its final value) `CP-067`; the step does not. The caller owns what returned work does. A step run in a separate process cannot carry pending work across the process boundary; that return is refused with an error rather than replaced by a value.
