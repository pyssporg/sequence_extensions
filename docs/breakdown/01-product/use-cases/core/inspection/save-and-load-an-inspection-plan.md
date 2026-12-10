---
id: CP-055
type: capability
title: Save and load an inspection plan
summary: Persist the inspection scope, parameters, and policy and restore them later
date: 2026-12-10
status: current
---

# Save and load an inspection plan

## Purpose

The program author resuming an inspection uses this capability to save its plan and load it in another process; without it, the chosen scope and parameters are lost.

---

A caller exports the inspected graph as a plan and later constructs a graph from that plan. The plan is the portable inspection state: node identity, scope, parameters, and policy. It carries no provisional values. Loading rebuilds a partial graph; resolving runs only the declared `auto_resolve` frontier. A later run ignores the scope and executes every node.

**The request** is "save this inspection so I can load it later."

**The goal** is to resume the chosen inspection without deciding every node again.

**The observable outcome** is a plan document that round-trips scope, parameters, and policy; loading it reconstructs the graph, and a run executes every node without reusing inspection values.

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045`, (Control what an inspection may execute) `CP-049`, and (Re-inspect a flow with new parameters) `CP-051`; the browser writes the plan as a file.

**Where it strains.** A saved plan can drift from the code, an unresolved node stays unresolved, and the plan is not a run log or a value snapshot.
