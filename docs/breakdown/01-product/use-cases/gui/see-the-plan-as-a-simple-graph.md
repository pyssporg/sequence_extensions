---
id: CP-038
type: capability
title: See the plan as a simple graph
summary: Draw the plan as a simple graph without inspecting inner fan-out
date: 2026-12-10
status: current
---

# See the plan as a simple graph

## Purpose

The operator deciding whether to run a flow uses this capability to read the
plan as a simple graph; without it, the preview is a list of parameters rather
than a shape.

---

The browser draws the plan as a simple graph: one box per plan step, plus a box
for the flow's own inputs, with links, input values, and effective policy. It
presents the plan that (See a flow before it runs) `CP-031` defines and adds no
run of its own; work created inside a step is not shown, and that deeper view is
(Inspect a flow before a run) `CP-045`.

**The request** is "show me the plan as a graph."

**The goal** is to read the plan's shape and inputs quickly.

**The observable outcome** is a top-to-bottom graph with one box per plan step
and one box for the flow's own inputs; links show which step waits on which;
each box shows its input values and effective policy; producing the graph runs
no step and writes no run record; and work created inside a step is absent.

1. Every step in the plan has one box, and the flow's own inputs have their own
   box.
2. Links run from a dependency to the step that waits on it; a step with no
   dependency feeds the input box.
3. Input values and effective policy are readable on the box or when it is
   selected.
4. Producing the graph runs no step and writes no run record, and Execute stays unavailable until a preview exists.
5. Work created inside a step does not appear; that deeper view is (Inspect a
   flow before a run) `CP-045`.

**The evidence** is `tests/gui/test_static.py`: the layout is exercised under
Node for the root input box, the links, and the top-to-bottom positions; the
browser paint itself has no automated rendering test, and the same file only
checks that the graph module parses and builds text safely.

**Where it fits.** It sits after loading and selecting a flow in the GUI; the
plan it presents is (See a flow before it runs) `CP-031`, and the deeper
inspection is (Inspect a flow before a run) `CP-045`.

**Where it strains.** The graph stops at the plan; work created inside a step
stays invisible, and the view is offline (The GUI is local and offline)
`REQ-002`.
