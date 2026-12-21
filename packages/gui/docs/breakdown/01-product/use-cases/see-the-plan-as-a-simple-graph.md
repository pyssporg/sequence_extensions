---
id: CP-038
type: capability
title: See the plan as a graph
summary: The plan's steps, dependencies, inputs, and policy are readable as a graph; inner work stays hidden until a selected node is resolved into provisional values
date: 2026-12-10
status: current
---

# See the plan as a graph

## Purpose

The operator deciding whether to run a flow uses this capability to read the plan's shape, dependencies, inputs, and policy as a graph; without it, the preview is a list of parameters rather than a shape.

---

The operator needs to see the plan's shape before starting a run: which steps it contains, how they depend on one another, what inputs they carry, and which policy will apply. Selecting a flow builds a root-only draft and auto-plans the full document; the view presents the constructed plan and starts no run; work created inside a step stays hidden until the operator resolves that node, which expands its inner work and shows provisional values for resolved nodes without writing a run record.

**The request** is "show me the plan as a graph."

**The goal** is to read the plan's shape, dependencies, inputs, and policy quickly, then resolve a selected node to see its inner work.

**The observable outcome** is that the view shows every plan step and the flow's inputs, the dependency between steps, each step's input values and effective policy, and none of the work created inside a step until a selected node is resolved into expanded work and provisional values.

1. Every step in the plan appears, and the flow's inputs appear as their own starting point.
2. Dependencies are visible: each step shows what it waits on, and a step with no dependency depends only on the flow's inputs.
3. Input values and the policy that will apply are readable from the view.
4. The view starts no run and writes no run record; resolving a selected node runs only its needed work and writes no run record.
5. Work created inside a step starts hidden; resolving a selected node (its **Resolve node** button or a left-button double-click) expands that node's work and shows provisional resolved values, and only executing writes a run record.
6. The node editor toggles the selected occurrence's `auto_resolve` flag in the plan; auto-replanning preserves that edit for the same identity.

**Where it fits.** It presents the plan that (Pick a flow to run) `CP-083` selects and that (Set a run's inputs in the browser) `CP-084` edits; resolving a selected node shows its inner work and provisional values in place.

**Where it strains.** The view shows inner work only after that node is resolved; work inside an unresolved step stays invisible, and a resolved value is provisional rather than a run record. The view is offline (The GUI is local and offline) `REQ-002`.
