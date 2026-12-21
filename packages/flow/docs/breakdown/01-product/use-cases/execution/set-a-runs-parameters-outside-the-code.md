---
id: CP-026
type: capability
title: Set a flow's parameters outside the code
summary: A run's root inputs and per-step retry, pause, time limit, and payload capture are set outside the code, with explicit code outranking the plan, the plan outranking the step declaration, and the declaration outranking the built-in default, value by value, without a code edit
date: 2026-10-16
status: current
---

# Set a flow's parameters outside the code

## Purpose

The operator tuning tonight's campaign without a Python edit uses this capability to set root inputs and per-step policy in one external plan; without it, every change requires a code edit and a redeploy.

---

The operator needs to change root inputs and per-step retry, pause, time limit, and payload capture without editing Python. One plan outside the code carries those values, and when code, the plan, and the step's own declaration all describe the same step, the operator needs to know which value applies.

**The request** is "tune retries, pause, timeout, payload capture, and the root's inputs without editing Python."

**The goal** is an external plan that starts the run with tuned values and no code edit, where precedence is settled value by value before the run and invalid input, step, or setting is rejected before execution.

**The observable outcome** is that one plan carries the root input values and each step's retry, pause, time limit, and optional payload-capture policy. For each of those four values, explicit code outranks the external plan, the plan outranks the step's own declaration, and the declaration outranks the built-in default; one attempt may mix these sources, and precedence is decided before the run. An unknown input, step, or setting is rejected before execution, naming what the run cannot use, and the plan starts the run without editing the campaign's source.

1. Root input values and each step's retry, pause, time limit, and payload capture are set in one external plan without editing Python.
2. For each of retry count, pause, time limit, and payload capture, explicit code outranks the external plan, which outranks the step's own declaration, which outranks the built-in default; one attempt may mix these sources, and precedence is decided before the run.
3. An unknown input, step, or setting is rejected before execution, naming what the run cannot use.
4. The plan starts the run without editing the campaign's source.
5. The plan does not choose which flow to run and does not control the execution environment; those choices stay with the code that starts the run.

**Where it fits.** The plan's shape and per-step policy are (See a flow before it runs) `CP-031`; its root input surface is (See the settable inputs of a flow before a run) `CP-086`; previewing a change before running is (Override an input for one node occurrence) `CP-033`; flow selection is external to the document, in the runner package's shell application. The decision to keep execution-environment settings outside the document is recorded in the product-wide decision archive.

**Where it strains.** Parameter values the code binds explicitly cannot be overridden, and the plan neither chooses the flow nor controls the environment. Only retry, pause, time limit, and payload-capture policy is set per step; there is no run-level policy control, and the plan supplies concrete values for the three timing settings while payload capture is optional.
