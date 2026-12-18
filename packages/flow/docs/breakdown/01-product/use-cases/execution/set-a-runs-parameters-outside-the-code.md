---
id: CP-026
type: capability
title: Set a flow's parameters outside the code
summary: A run's root inputs and per-step retry, backoff, timeout, and payload capture are set outside the code; outside policy beats step policy, explicit code values win, and the run starts without a code edit
date: 2026-10-16
status: current
---

# Set a flow's parameters outside the code

## Purpose

The operator tuning tonight's campaign without a Python edit uses this capability to set root inputs and per-step policy in one external plan; without it, every change requires a code edit and a redeploy.

---

The operator needs to change root inputs and per-step retry, backoff, timeout, and payload capture without editing Python. One plan outside the code carries those values while explicit code values keep winning and the supporting code keeps the final say over what it binds.

**The request** is "tune retries, backoff, timeout, payload capture, and the root's inputs without editing Python."

**The goal** is an external plan that starts the run with tuned values and no code edit, where policy supplied outside the code beats policy declared on the step, explicit parameter values in code cannot be overridden, and invalid input, step, or setting is rejected before execution.

**The observable outcome** is that one plan carries the root input values and each step's retry, backoff, timeout, and optional payload-capture policy; policy supplied outside the code beats policy declared on the step; explicit parameter values in code keep winning and the built-in default fills the rest; an unknown input, step, or setting is rejected before execution naming what the run cannot use; and the plan starts the run without editing the campaign's source.

1. Root input values and each step's retry, backoff, timeout, and payload capture are set in one external plan without editing Python.
2. Policy supplied outside the code beats policy declared on the step, while a parameter value the code binds explicitly cannot be overridden and a built-in default fills the rest.
3. An unknown input, step, or setting is rejected before execution, naming what the run cannot use.
4. The plan starts the run without editing the campaign's source.
5. The plan does not choose which flow to run and does not control the execution environment; those choices stay with the code that starts the run.

**Where it fits.** The plan's shape and per-step policy are (See a flow before it runs) `CP-031`; its root input surface is (See the settable inputs of a flow before a run) `CP-086`; flow selection is external to the document, in the runner package's shell application. The decision to keep execution-environment settings outside the document is recorded in the product-wide decision archive.

**Where it strains.** Parameter values the code binds explicitly cannot be overridden, and the plan neither chooses the flow nor controls the execution environment. Only retry, backoff, timeout, and payload-capture policy is set per step; there is no run-level policy control.
