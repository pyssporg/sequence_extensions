---
id: CP-038
type: capability
title: See the graph before anything runs
summary: Nodes, edges, fan-out, parameters, and policy before execution
date: 2026-11-12
status: current
---

# See the graph before anything runs

## Purpose

The operator deciding whether a flow is worth running uses this capability to
read its structure and parameters first; without it, the decision rests on the
flow code alone.

---

The operator sees every reachable node, its links, its fan-out width, its
parameters, and its effective policy, while no submitted node body has run.

**The request** is "show me what this flow will do before I spend a run."

**The goal** is to judge the shape and the inputs from the preview alone.

**The observable outcome** is that a top-to-bottom graph draws one box per node
instance with links, parameters, and effective retry and timeout policy; the
browser draws it offline (How the graph is laid out offline) `INFO-035`.

**Where it fits.** This follows the choice of a module and flow
(Choose which flow to run) `CP-037` and precedes Execute
(Execute a flow and watch it run) `CP-040`.

**Where it strains.** Fan-out created inside a node body is invisible; only
fan-out in the orchestration appears.
