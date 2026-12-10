---
id: CP-057
type: capability
title: Run a flow from a host program
summary: A host program makes one call to run a chosen flow and gets its plan and run back — the smallest run surface over the core
date: 2026-12-10
status: current
---

# Run a flow from a host program

## Purpose

The integrator driving a run from a host program uses this capability to run a
chosen flow in one call and get its plan and result; without it, every host
rebuilds the same loading and selection around the core.

---

A host program needs to run one flow without building its own launcher. It
points at the code that defines the flow, chooses one flow when the code holds
several, or supplies a plan; it wants the selected flow, the plan, and the run
back, with its working directory left as it found it.

**The request** is "run the flow this module or plan names, and give me the
result."

**The goal** is to name a flow once — by the code that defines it and an
optional flow name, or by a plan — and get the selected flow, its plan, and its
run back, or the plan alone, without rebuilding the launcher in the host.

**The observable outcome** is that the host names the flow by module or file
path, or supplies a plan; a code file with one flow runs without a name, and an
ambiguous or unknown selection fails before any step runs; a plan is accepted
only in the expected format, and any edits it carries are applied before the
run; the host gets the selected flow, the plan, and the run back, or only the
plan when it asks; the working directory it chose stays in force for the whole
call and is restored even when an error escapes.

1. A flow file with exactly one flow runs without a flow name; an ambiguous or
   unknown name fails before any step runs and names the alternatives.
2. A plan is accepted only in the expected format; a malformed or wrong-format
   plan fails before execution.
3. Asking for the plan alone returns the plan, starts no run, and writes no run
   record.
4. The call returns the selected flow, the plan, and the run, and the working
   directory is restored after the call, including on failure.
5. It stays one call: it adds no preview, plan editing, or job control; a host
   that needs those uses the core.

**The evidence** is `tests/runner/test_headless.py`.

**Where it fits.** It consumes the library contract (Embed the engine in a host
application) `CP-027`. The shell (Start runs from a shell or pipeline) `CP-028`
and the browser are richer surfaces with their own selection, preview, and job
control, beyond this one call.

**Where it strains.** It runs one flow with the caller's settings and no
preview, plan editing, or job control; a host that needs CPU-bound work in
separate processes or a live job view supplies that itself. It is an
application surface, not an engine capability.
