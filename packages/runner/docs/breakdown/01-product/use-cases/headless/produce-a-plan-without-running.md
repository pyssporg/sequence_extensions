---
id: CP-081
type: capability
title: Produce a plan without running
summary: An integrator or reviewer can get the plan for a run without executing anything; the plan can be reviewed, handed off, or supplied to a later run, and no run record is written
date: 2026-12-14
status: current
---

# Produce a plan without running

## Purpose

The integrator or reviewer preparing or handing off a run uses this capability to obtain the run's plan alone; without it, seeing the plan means executing the flow.

---

A host wants to inspect or hand off a run before it executes, or feed a known plan into a later run. It names a flow and its inputs, or supplies an existing plan, and receives the plan that would be used, with nothing executed and no run record written.

**The request** is "give me the plan this run would use, without running it."

**The goal** is to obtain the plan for a named flow and its inputs, or for a supplied plan after overrides, so a reviewer or another host can inspect, carry, or reuse it with nothing executed.

**The observable outcome** is that the caller receives the plan with no run attached; a supplied plan is accepted only in the expected format; overrides apply in the order given without changing a supplied plan; no flow step runs and no run record is written; and a plan-only result reports no verdict.

1. A valid request returns the plan for the selected flow and its inputs with no run attached.
2. A supplied plan is accepted only in the expected format; a wrong-format plan is refused before any step runs.
3. Root input and per-flow-step overrides apply in the order given, a supplied plan is left unchanged, and malformed or unsupported overrides are refused before any run.
4. The request runs no flow step and writes no run log.
5. The returned plan can be supplied to a later run as its plan.

**Where it fits.** The flow package's (See a flow before it runs) capability owns the plan's shape and no-execution contract, and its (Set a flow's parameters outside the code) capability owns external inputs and step policy; comparing an override's effect is its (See an override's effect before the run) capability. This leaf consumes (Run a flow from a host program) `CP-057`, takes flow selection from (Discover what a module can run) `CP-080`, and precedes (Read the verdict of a headless run) `CP-082` when the caller later executes the same plan.

**Where it strains.** It returns the plan and writes nothing; the caller saves it, passes it on, or edits it elsewhere. It does not display the plan or compare two plans; comparison is the flow package's (Diff two plan exports) capability.
