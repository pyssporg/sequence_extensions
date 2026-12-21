---
id: CP-038
type: capability
title: Prepare a run in the browser
summary: Choose a project flow and shape its plan in the browser — flow inputs, exposed step values, and per-occurrence policy — before any run record exists
date: 2026-12-10
status: current
---

# Prepare a run in the browser

## Purpose

The operator preparing a run uses this capability to choose a project flow and shape its plan's inputs, step values, and policy before execution; without it, a run needs a terminal and a code edit.

---

The operator who does not write Python needs to prepare a flow run from the project without typing an import path or editing code. The browser lists the project's flow files and shows the flows each declares; choosing one makes it the target of the plan and the run. The plan's steps, dependencies, inputs, and policy are readable as a graph, and a selected step can be expanded to show its inner work and provisional values without writing a run record.

**The request** is "let me choose the flow and get the plan ready to run without editing Python."

**The goal** is a prepared plan for one chosen flow, carrying the operator's values for flow inputs, exposed step values, and per-step policy, with no run record written until execution.

**The observable outcome** is that the operator chooses a flow, reads its plan as a graph, sets values and policy for one occurrence, and sees no run record until execution; a required input left empty stops planning and names the input, code-bound values stay protected with the reason, and unchanged values are not recorded as edits.

1. Project flow files are listed, opening one shows the flows it declares, and choosing a flow makes it the plan's and the run's target without an import path; planning and starting are refused until a flow is chosen.
2. The plan shows every step, its dependency, input values, and policy; a selected step can be expanded to show its inner work and provisional values without writing a run record.
3. Flow inputs and exposed step values show their type, default, and required mark; one occurrence's edit leaves its siblings unchanged, an unchanged value is not recorded as an edit, and a value the flow code binds stays protected with its reason.
4. Retry, retry delay, timeout, and payload saving for one occurrence can be set in the current plan; siblings and code stay unchanged, the plan carries the edit into later runs, re-planning re-applies it to the same occurrence and warns when that occurrence is gone, and an unchanged policy value is not an edit.
5. An edited value or policy in the plan reaches the run: plan policy overrides the step's own declaration, while a value the flow binds explicitly keeps winning; the chosen flow is carried into the plan and the run, and nothing is written as a run record until execution.

**Where it fits.** It prepares the plan that (Start a run and read its verdict) `CP-085` executes; live progress once the run starts is (Watch a run while it runs) `CP-062`, and stopping it early is (Cancel a running job) `CP-087`. The engine's pre-run planning and inspection promises remain with the flow breakdown; this leaf owns browser preparation.

**Where it strains.** The project listing covers only Python flow files and plan files; a Python file that declares no flow shows that none were found, and an imported plan's target is inferred from the flows it names and stays unset when ambiguous. Only values the plan exposes can be set: a gather step has no parameters, an unsupported value stays fixed with a note, and an edit whose occurrence no longer exists after re-planning is skipped with a warning rather than applied to same-named siblings. Policy edits live in the current plan until it is replaced, so they are not scoped to one execution. Work inside an unresolved step stays hidden, and a resolved value is provisional rather than a run record. The view is offline (The GUI is local and offline) `REQ-002`.
