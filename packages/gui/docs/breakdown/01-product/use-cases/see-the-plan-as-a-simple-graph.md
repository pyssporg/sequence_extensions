---
id: CP-038
type: capability
title: Prepare a run in the browser
summary: Choose a project flow, shape its inputs and per-occurrence policy, and keep its override-and-exploration view synchronized before and after execution
date: 2026-12-10
status: current
---

# Prepare a run in the browser

## Purpose

The operator preparing and reviewing a run uses this capability to shape and synchronize its override-and-exploration view in the browser; without it, editing and inspecting saved intent needs a terminal and code changes.

---

The operator needs to prepare a flow without editing Python. The browser lists flow files and their flows; choosing one targets the plan and run. The graph shows known steps, dependencies, inputs, and policy. Resolving a selected step exposes inner work and provisional values without writing a run record.

**The request** is "let me choose the flow and get the plan ready to run without editing Python."

**The goal** is a prepared override-and-exploration document for one chosen flow, carrying the operator's values and per-step policy with no run record until execution, then showing the synchronized post-execution view.

**The observable outcome** is that the operator chooses a flow, edits one exact occurrence, and sees required-input, code-bound, and unchanged-value limits; no run record exists until execution.

1. Project flow files are listed, opening one shows the flows it declares, and choosing a flow makes it the plan's and the run's target without an import path; planning and starting are refused until a flow is chosen.
2. The plan shows every step, its dependency, input values, and policy; a selected step can be expanded to show its inner work and provisional values without writing a run record.
3. Flow inputs and exposed step values show their type, default, and required mark; one occurrence's edit leaves its siblings unchanged, an unchanged value is not recorded as an edit, and a value the flow code binds stays protected with its reason.
4. Retry, retry delay, timeout, and payload saving for one occurrence can be set in the current plan; siblings and code stay unchanged, synchronization restores the edit to the same occurrence, a stale identity is reported rather than applied name-wide, and an unchanged policy value is not an edit.
5. An edited value or policy in the plan reaches the run: plan policy overrides the step's own declaration, while a value the flow binds explicitly keeps winning; the chosen flow is carried into the plan and the run, and nothing is written as a run record until execution.
6. Execute completion replaces the active view with actual recomposed display data, preserves root and descendant overrides, marks old inspection values stale, and maps records by exact occurrence identity rather than arguments or arrival order.

**Where it fits.** It prepares the plan that (Start a run and read its verdict) `CP-085` executes; live progress once the run starts is (Watch a run while it runs) `CP-062`, and stopping it early is (Cancel a running job) `CP-087`. The engine's pre-run planning and inspection promises remain with the flow breakdown; this leaf owns browser preparation.

**Where it strains.** The project listing covers only Python flow files and plan files; a Python file that declares no flow shows that none were found, and a v4 import selects its real root while an explicit mismatch or older marker fails before changing the active view. Only values the plan exposes can be set: a gather step has no parameters, an unsupported value stays fixed with a note, and a stale occurrence identity is reported during synchronization rather than applied to same-named siblings. Policy edits live in the current plan until it is replaced, so they are not scoped to one execution. Work inside an unresolved step stays hidden, and a resolved value is provisional rather than a run record. The view is offline (The GUI is local and offline) `REQ-002`.
