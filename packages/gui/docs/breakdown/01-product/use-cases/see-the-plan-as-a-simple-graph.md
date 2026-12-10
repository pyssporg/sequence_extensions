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

The operator sees the plan as a simple graph: one box per plan step, plus a box
for the flow's inputs, with links, input values, and the policy that will apply.
It presents the plan that (See a flow before it runs) `CP-031` defines and
starts no run of its own; work created inside a step is not shown, and that
deeper view is (Inspect a flow before a run) `CP-045`.

**The request** is "show me the plan as a graph."

**The goal** is to read the plan's shape and inputs quickly.

**The observable outcome** is a graph with one box per plan step and one box for
the flow's inputs; links show which step waits on which; each box shows its
input values and the policy that will apply; and work created inside a step is
absent.

1. Every step in the plan has a box, and the flow's inputs have their own box.
2. Links show which step waits on which; a step with no dependency depends only
   on the flow's inputs.
3. Input values and the policy that will apply are readable from the graph.
4. The view starts no run and writes no run record.
5. Work created inside a step does not appear; that deeper view is (Inspect a
   flow before a run) `CP-045`.

**The evidence** is `packages/gui/tests/test_static.py`: the graph build and layout are
exercised for the input box and the links; the on-screen rendering itself has
no automated test, and the same file only checks that the graph data builds and
its text is escaped.

**Where it fits.** It presents the plan (See a flow before it runs) `CP-031`
defines; the deeper inspection is (Inspect a flow before a run) `CP-045`.

**Where it strains.** The graph stops at the plan; work created inside a step
stays invisible, and the view is offline (The GUI is local and offline)
`REQ-002`.
