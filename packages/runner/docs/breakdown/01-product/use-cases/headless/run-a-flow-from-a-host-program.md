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

A host program needs to run one flow without building its own launcher. It names the code and an optional flow, or supplies a current plan whose real root selects the flow, and gets the selected flow, its plan, and the run back, or the plan alone; the host's working directory is unchanged.

**The request** is "run the flow this code or plan names, and give me the plan or the result."

**The goal** is to identify a flow once — by code and an optional name, or by a current plan's real root — and get the selected flow, its plan, and its finished fresh result back from one call, or the plan alone, without rebuilding the launcher.

**The observable outcome** is the selected flow and its current v4 override-and-exploration view, either alone or with a finished fresh run and its account. Root inputs and explicit overrides remain authoritative while cached structure and metadata stay display-only. Strict display planning runs no step and stays unvalidated; operational expansion synchronizes current code and overrides first. The host's working directory is restored after success or failure.

1. A current plan's real root selects its flow and an explicit name must match; fresh input uses an external name or the module's only flow, and ambiguous or unknown selection fails before any step runs.
2. A supplied document is accepted only as current v4 override-and-exploration data; ordered explicit overrides leave the caller's document unchanged, malformed input fails before any run, and a returned view can be supplied later.
3. Strict display planning returns unvalidated saved exploration with no verdict, runs no step, and writes no run record. Automatic expansion synchronizes current code and overrides before executing permitted work.
4. A finished run gives its verdict, result, duration, log location, and failures. Its returned plan is a synchronized post-execution view with root and descendant overrides preserved, not executable effective state.
5. The host's working directory is unchanged after the call, including on failure; it stays one call and adds no preview, plan editing, or job control.

**Where it fits.** It consumes the flow package's (Embed the engine in a host application) capability; setting inputs and policy from an external plan is its (Set a flow's parameters outside the code) capability, and seeing that plan before a run is its (See a flow before it runs) capability. Discovery of what a module can run is (Discover what a module can run) `CP-080`; the shell's process outcome is (Start runs from a shell or pipeline) `CP-028`; and reaching a scheduler is (Run a flow at HPC through a recipe) `CP-083`. The shell and browser are richer surfaces with selection and preview; running-job control belongs to the browser.

**Where it strains.** It runs one flow with the caller's settings and no interactive preview, plan editing, or job control; a host that needs those supplies them itself. It returns after the call with the plan or finished result rather than live progress. Only a plan request with automatic expansion disabled guarantees zero body calls; targeted inspection is available through the separate resolve operation. A failed call surfaces the failure with its run account rather than returning a verdict.
