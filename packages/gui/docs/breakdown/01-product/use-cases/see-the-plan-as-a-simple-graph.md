---
id: CP-038
type: capability
title: See the plan as a graph
summary: The plan's steps, dependencies, inputs, and policy are readable as a graph; inner fan-out stays hidden
date: 2026-12-10
status: current
---

# See the plan as a graph

## Purpose

The operator deciding whether to run a flow uses this capability to read the plan's shape, dependencies, inputs, and policy as a graph; without it, the preview is a list of parameters rather than a shape.

---

The operator needs to see the plan's shape before starting a run: which steps it contains, how they depend on one another, what inputs they carry, and which policy will apply. The view presents the plan a preview defines and starts no run of its own; work created inside a step stays out of it, and that deeper view belongs to flow inspection.

**The request** is "show me the plan as a graph."

**The goal** is to read the plan's shape, dependencies, inputs, and policy quickly.

**The observable outcome** is that the view shows every plan step and the flow's inputs, the dependency between steps, each step's input values and effective policy, and none of the work created inside a step.

1. Every step in the plan appears, and the flow's inputs appear as their own starting point.
2. Dependencies are visible: each step shows what it waits on, and a step with no dependency depends only on the flow's inputs.
3. Input values and the policy that will apply are readable from the view.
4. The view starts no run and writes no run record.
5. Work created inside a step does not appear; the deeper view belongs to flow inspection.

**Where it fits.** It presents the plan that (Pick a flow to run) `CP-083` selects and that (Set a run's inputs in the browser) `CP-084` edits; the deeper inspection of inner work belongs to a separate flow-inspection capability.

**Where it strains.** The view stops at the plan: work created inside a step stays invisible. The view is offline (The GUI is local and offline) `REQ-002`.
