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
names the code that defines the flow, chooses one flow when that code holds
several, or supplies a plan; it gets the selected flow, the plan, and the run
back, and its working directory is unchanged.

**The request** is "run the flow this code or plan names, and give me the
result."

**The goal** is to name a flow once — by the code that defines it and an
optional flow name, or by a plan — and get the selected flow, its plan, and its
run back, or the plan alone, without rebuilding the launcher in the host.

**The observable outcome** is that the host names the code that defines the
flow, with an optional flow name, or supplies a plan; a code file with one flow
runs without a name, and an ambiguous or unknown selection fails before any step
runs; a plan is accepted only in the expected format, and the values it carries
take effect before the run; the host gets the selected flow, the plan, and the
run back, or only the plan when it asks; the host's working directory is
unchanged after the call, including when it fails.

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

**The evidence** is `packages/runner/tests/test_headless.py:44`.

**Where it fits.** It consumes the engine's host-application embedding
contract, owned by the flow breakdown. The shell (Start runs from a shell or
pipeline) `CP-028` and the browser are richer surfaces with their own selection,
preview, and job control, beyond this one call.

**Where it strains.** It runs one flow with the caller's settings and no
preview, plan editing, or job control; a host that needs those supplies them
itself.
