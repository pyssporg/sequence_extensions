---
id: CP-083
type: capability
title: Pick a flow to run
summary: Choose a project flow and its starting point without typing an import path
date: 2026-12-14
status: current
---

# Pick a flow to run

## Purpose

The operator who does not write Python uses this capability to choose a project flow and its starting point, so a run can start without an import path; without it, only a prepared plan can be run.

---

The operator who does not write Python needs to run a flow from the project without typing an import path. The project's flow files are available to choose from; choosing a file shows the flows it declares, and choosing one of them makes that flow the plan's and the run's target.

**The request** is "let me pick the flow to run from what is in this project."

**The goal** is to turn a project flow file and one declared flow into a selected run target without an import path.

**The observable outcome** is that the project's flow files are listed, opening one shows the flows it declares, choosing a flow makes the plan and the run target it, and planning or starting is refused until a flow is chosen.

1. Project flow files are listed, and no import path is typed to reach a flow.
2. Opening a flow file shows the flows it declares, and the operator can choose one as the run target.
3. Planning and starting refuse a missing choice and say how many flows are available.
4. The chosen flow is carried into the plan and the run request.

**Where it fits.** It precedes (See the plan as a graph) `CP-038`, which presents the plan for the chosen flow, and (Set a run's inputs in the browser) `CP-084`, which edits that plan. The run it enables is (Start a run and read its verdict) `CP-085`, and live progress after that start is (Watch a run while it runs) `CP-062`.

**Where it strains.** The operator still supplies an absolute project-root path once. The browser lists only Python flow files and plan files, and treats any Python file as a candidate flow: a file that declares no flow shows that none were found rather than being filtered out, and a file that is not a Python module fails when its flows are discovered. When a plan is imported rather than picked from a file, the starting flow is inferred from the flows the plan already names and stays unset when that guess is ambiguous.
