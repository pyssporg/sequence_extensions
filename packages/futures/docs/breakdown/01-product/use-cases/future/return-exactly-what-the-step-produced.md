---
id: CP-095
type: capability
title: Return exactly what the step produced
summary: A step's own result is exactly what its body returned, including a pending result, with no implicit resolution or waiting.
date: 2026-12-18
status: current
---

# Return exactly what the step produced

## Purpose

The caller relying on a step's value uses this capability to get exactly what the step produced; without it, a returned pending result can be mistaken for its resolved value or silently replaced.

---

A step's result is what its body returned: a plain value, or a pending result as itself. The step neither waits for, resolves, schedules, nor replaces a returned pending result, and a failure settles the step as a failure rather than a value. Resolving returned work belongs to (Resolve returned work to its final value) `CP-067` when an evaluation resolves it; standalone execution does not.

**The request** is "give me exactly what this step returned, even when it is a pending result."

**The goal** is the step's own result stored exactly as produced, with no implicit resolution or scheduling of returned pending work.

**The observable outcome** is that a caller reading the step's own result gets exactly what its body returned — a plain value, a pending result as itself, or a failure — while returning pending work starts nothing and waits for nothing.

1. A plain returned value is reported on read.
2. A returned pending result is reported as the step's own result, never flattened into its eventual value.
3. Returning pending work does not start, schedule, wait for, or resolve it; the step settles once its body returns.
4. A failure reports as failure, not a value, and a returned pending result that later fails does not change the step's successful result.

**Where it fits.** Reading it is (Wait for and inspect a step's own result) `CP-068`; running it alone is (Run one step on its own) `CP-093`; resolving returned work is (Resolve returned work to its final value) `CP-067`; composing inputs is (Compose steps whose inputs are other steps' results) `CP-094`.

**Where it strains.** A caller wanting the inner value must read the returned pending result or let an evaluation resolve it through (Resolve returned work to its final value) `CP-067`; the step does not, and the caller owns what returned work does. A step run in a separate process cannot carry pending work across the process boundary; that return is refused with an error, not replaced by a value.
