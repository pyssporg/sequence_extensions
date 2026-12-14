---
id: CP-083
type: capability
title: Pick a flow to run
summary: Choose a flow module and its root node from the project, without an import path
date: 2026-12-14
status: current
---

# Pick a flow to run

## Purpose

The operator who does not write Python uses this capability to choose a flow module and its root node from the project, so a run can start without an import path; without it, only a prepared plan can be run.

---

The operator browses the project, opens a `.py` file, and selects one of the flow nodes that file declares as the run's root. The browser asks the engine for the module's nodes and keeps the selection, so no import string or module path is typed.

**The request** is "let me pick the flow to run from what is in this project."

**The goal** is to turn a project file and one declared flow node into a selected run target.

**The observable outcome** is that the project's `.py` files are listed, opening one lists its flow nodes, choosing a node marks it as the root, and Evaluate or Execute refuse until a root is chosen; the selected file and node are what the plan and run request carry.

1. The project tree lists `.py` and `.json` files under the project root; no import path is typed to reach a flow module.
2. Opening a `.py` file lists the flow nodes it declares, and one card can be selected as the root.
3. Evaluate and Execute refuse a missing root and name how many flow nodes are available.
4. The chosen file and root node are sent with the plan and run request.

**The evidence** is `packages/gui/tests/test_static.py:292-297`, which checks
that clicking a `.py` selects a flow and a `.json` imports a plan;
`:343-363`, which checks the node inventory's discovery route and card markup;
and `:210-239`, which runs the helper that refuses Evaluate or Execute without
a selected flow. `packages/gui/tests/test_api.py:163-172` proves `/api/discover`
returns node cards, and `:147-160` proves an evaluate names the selected flow.
No test drives a click through the browser to a run, so selection reaching
`/api/execute` is not proven end to end; the source paths are
`app.js:413-435`, `:455-471`, `:520-540`, and `:684-690`.

**Where it fits.** It precedes (See the plan as a simple graph) `CP-038`, which
draws the plan for the flow this leaf selects, and (Set a run's inputs in the
browser) `CP-084`, which edits the plan that selection produces. The run it
enables is (Start a run and read its verdict) `CP-085`, and live progress after
that start is (Watch a run while it runs) `CP-062`.

**Where it strains.** The tree browser still needs an absolute project-root
path typed once (`app.js:349-363`), lists only `.py` and `.json` files
(`files.py:9`, `:68-69`), and treats any `.py` as a candidate flow module: a
file that declares no flow nodes shows "No nodes found" rather than being
filtered out (`app.js:520-539`), and a file that is not a Python module fails
at discovery (`test_engine.py:374-383`). When a plan is imported instead
of clicked, the root is inferred by eliminating the flows the plan already
names and is left unset when that guess is ambiguous (`app.js:473-502`;
`test_static.py:132-207`).
