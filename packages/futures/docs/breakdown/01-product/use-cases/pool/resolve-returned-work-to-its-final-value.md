---
id: CP-067
type: capability
title: Resolve returned work to its final value
summary: Evaluation resolves returned work recursively at the root and in inputs, runs same-graph work once, joins outside work value-only, and surfaces failures and cycles.
date: 2026-12-18
status: current
---

# Resolve returned work to its final value

## Purpose

The caller evaluating a graph whose steps can return pending work uses this capability to read the final value and have dependents receive it; without it, callers must wait and unwrap returned work themselves.

---

A step may return a pending result; its own result stays that pending result through (Return exactly what the step produced) `CP-095`. When an evaluation produces a value or supplies an input, it resolves returned work, and work returned in turn, to a final value, evaluating same-graph returned work once. An outside pending result joins value-only and never becomes a step or connection; resolution does not merge attempt bounds or records from returned work.

**The request** is "when a step hands back pending work, give me the final value and give the same value to any step that consumes it."

**The goal** is the evaluation resolving returned work recursively at the root and in dependency inputs until a final value, with same-graph work evaluated once, inner failure surfaced, cycles failed visibly, and no execution capacity held while waiting on the handoff.

**The observable outcome** is that the caller and every dependent see the final value instead of pending work, with same-graph work run once and failures or cycles surfaced rather than hanging.

1. When the requested step returns pending work, the evaluation yields the final value, recursively through further returned work.
2. When a dependency input step returns pending work, each dependent receives its resolved final value.
3. Same-graph returned work runs once; outside pending work joins for value or failure only and stays invisible as a step or connection.
4. A failure inside returned work surfaces and reaches a dependent instead of a value; a returned-work cycle fails visibly instead of hanging.
5. Resolution holds no execution capacity while returned work is pending, so the caller needs no separate wait loop.

**Where it fits.** A step's own result is (Return exactly what the step produced) `CP-095`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; seeing returned connections is (Inspect a graph's shape and connections) `CP-088`; what a resolved failure does is (Cancel only work that depends on a failure) `CP-076`.

**Where it strains.** Resolution belongs to evaluation, not the step: a standalone step result is never flattened, and a direct read returns the pending result. Resolution does not merge attempt bounds or records from returned work; the caller still owns what returned work does, how long it runs, and how its failure is interpreted.
