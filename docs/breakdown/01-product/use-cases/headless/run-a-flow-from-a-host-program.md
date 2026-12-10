---
id: CP-057
type: capability
title: Run a flow from a host program
summary: A host program calls the headless run API to load a module, select a flow, gate a plan, and get the run back — the minimal one-call surface over the core
date: 2026-12-10
status: current
---

# Run a flow from a host program

## Purpose

The integrator driving a run from a host program uses this capability to load, select, gate, and run a flow in one call; without it, every host re-implements module loading and flow selection the core does not own.

---

The headless run API is one minimal importable call over the core: it loads a flow module, selects the root, gates a plan document, applies overrides, and returns the run. It is the small path a host program embeds when a single run call is enough.

**The request** is "run the flow this module or plan names, and give me the result."

**The goal** is to name a flow once — by module and optional flow name, or by a plan document — and get the selected flow, its plan, and its run back without re-implementing the application steps the library does not own.

**The observable outcome** is that the host names a module or package by dotted name or path; picks the root flow when the module holds more than one and gets a clear error otherwise; optionally gates a plan document to the plan schema and applies overrides before the run; gets the selected flow name, the plan, and the run back, or only the plan when it asks for plan-only; and has the working directory entered for load, plan, and run and restored even when an error escapes.

1. A module with exactly one node runs without a flow name; an ambiguous or unknown name fails before any node runs.
2. A plan document is accepted only when it carries the plan schema marker; a bad plan fails before execution.
3. Plan-only returns the plan and no run.
4. The unit stays one call: it adds no preview, plan editing, or job control; a host that needs those uses the core.
5. The working directory is restored after the call, including on failure.

**The evidence** is `tests/runner/test_headless.py`.

**Where it fits.** It consumes the library contract (Embed the engine in a host application) `CP-027`. The shell (Start runs from a shell or pipeline) `CP-028` and the browser are richer surfaces with their own selection, preview, and job control, beyond this one call.

**Where it strains.** It is deliberately minimal and drives thread-mode runs: a process pool is constructed in code, not by the runner. It is an application surface, not an engine capability; loading, selection, and the plan gate stay out of the core.
