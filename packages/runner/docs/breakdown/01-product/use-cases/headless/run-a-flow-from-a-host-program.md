---
id: CP-057
type: capability
title: Run a flow from a host program
summary: A host program can run a chosen flow in one call and receive its plan and result, or the plan alone, with the host's working directory unchanged; it adds no preview, plan editing, or job control
date: 2026-12-10
status: current
---

# Run a flow from a host program

## Purpose

The integrator driving a run from a host program uses this capability to run a chosen flow in one call and receive its plan and result; without it, every host rebuilds loading and selection around the core.

---

A host program needs to run one flow without building its own launcher. It names the code that defines the flow, chooses one flow when that code holds several, or supplies a plan, and gets the selected flow, its plan, and the run back, or the plan alone; the host's working directory is unchanged.

**The request** is "run the flow this code or plan names, and give me the result."

**The goal** is to name a flow once — by the code that defines it and an optional flow name, or by a plan — and get the selected flow, its plan, and its result back from one call, or the plan alone, without rebuilding the launcher.

**The observable outcome** is that the host can point at an importable module, a Python file, or a package, or supply a plan; a single flow runs without a name, and an ambiguous or unknown selection fails before any step runs naming the alternatives; a plan is accepted only in the expected format and its values take effect before the run; the host receives the selected flow, the plan, and the run, or only the plan when asked, with no run record written for a plan-only request; and the host's working directory is unchanged after the call, including on failure.

1. A flow module, file, or package with exactly one flow runs without a flow name; an ambiguous or unknown name fails before any step runs and names the alternatives.
2. A plan is accepted only in the expected format, its values take effect before the run, and a malformed or wrong-format plan fails before execution.
3. The call returns the selected flow, the plan, and the run; asking for the plan alone returns the plan, starts no run, and writes no run record.
4. The host's working directory is unchanged after the call, including when the call fails.
5. It stays one call and adds no preview, plan editing, or job control; a host that needs those uses the core.

**Where it fits.** It consumes the flow package's (Embed the engine in a host application) capability; setting inputs and policy from an external plan is its (Set a flow's parameters outside the code) capability, and seeing that plan before a run is its (See a flow before it runs) capability. The shell (Start runs from a shell or pipeline) `CP-028` and the browser are richer surfaces with their own selection, preview, and job control, beyond this one call.

**Where it strains.** It runs one flow with the caller's settings and no preview, plan editing, or job control; a host that needs those supplies them itself. It returns after the call rather than reporting live progress, and a plan-only request performs no run and writes no record.
