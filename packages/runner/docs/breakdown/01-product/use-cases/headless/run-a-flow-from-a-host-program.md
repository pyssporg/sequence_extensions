---
id: CP-057
type: capability
title: Run a flow through the headless runner
summary: A host program can run a chosen flow in one call and receive a plan alone or a finished run with verdict, result, duration, log location, and failures; the working directory stays unchanged and it adds no preview, plan editing, or job control
date: 2026-12-10
status: current
---

# Run a flow through the headless runner

## Purpose

The integrator driving a run from a host program uses this capability to run a chosen flow in one call and receive either the plan alone or the finished run with its verdict; without it, every host rebuilds loading and selection around the core.

---

A host program needs to run one flow without building its own launcher. It names the code that defines the flow, chooses one flow when that code holds several, or supplies a plan, and gets the selected flow, its plan, and the run back, or the plan alone; the host's working directory is unchanged.

**The request** is "run the flow this code or plan names, and give me the plan or the result."

**The goal** is to name a flow once — by the code that defines it and an optional flow name, or by a plan — and get the selected flow, its plan, and its finished result back from one call, or the plan alone, without rebuilding the launcher.

**The observable outcome** is that the host can point at an importable module, a Python file, or a package, or supply a plan; a single flow runs without a name, and an ambiguous or unknown selection fails before any step runs naming the alternatives; a supplied plan is accepted only in the expected format; overrides apply in the order given and leave a supplied plan unchanged; a malformed or unsupported override fails before any run; a finished run gives its verdict, its result as readable plain data, its duration, its log location, and any error or failed steps, and a successful run's log location exists; a plan-only request returns the plan with no verdict, runs no step, and writes no run record; the returned plan can be supplied to a later run; and the host's working directory is unchanged after the call, including on failure.

1. A flow module, file, or package with exactly one flow runs without a flow name; an ambiguous or unknown name fails before any step runs and names the alternatives.
2. A supplied plan is accepted only in the expected format; root and per-step overrides apply in the order given and leave that plan unchanged, malformed or unsupported overrides fail before any run, and a plan returned by a plan-only request can be supplied to a later run.
3. Asking for the plan alone returns it with no verdict, runs no step, and writes no run record.
4. A finished run gives its verdict, its result as readable plain data, its duration, its log location, and any error or failed steps; a successful run's log location exists.
5. The host's working directory is unchanged after the call, including on failure; it stays one call and adds no preview, plan editing, or job control.

**Where it fits.** It consumes the flow package's (Embed the engine in a host application) capability; setting inputs and policy from an external plan is its (Set a flow's parameters outside the code) capability, and seeing that plan before a run is its (See a flow before it runs) capability. Discovery of what a module can run is (Discover what a module can run) `CP-080`; the shell's process outcome is (Start runs from a shell or pipeline) `CP-028`; and reaching a scheduler is (Run a flow at HPC through a recipe) `CP-083`. The shell and the browser are richer surfaces with their own selection, preview, and job control, beyond this one call.

**Where it strains.** It runs one flow with the caller's settings and no preview, plan editing, or job control; a host that needs those supplies them itself. It returns after the call with the plan alone or the finished result rather than reporting live progress, and a plan-only request runs no step and writes no record. A failed call surfaces the failure with its run account rather than returning a verdict.
