---
id: CP-087
type: capability
title: Export run arguments and outputs for documentation and debugging
summary: Captured argument and output values can be read or exported as plain JSON files beside the run record for documentation and debugging
date: 2026-12-18
status: current
---

# Export run arguments and outputs for documentation and debugging

## Purpose

The engineer documenting a run or debugging a failure uses this capability to read or export the captured argument and output values as plain JSON beside the run record; without it, values cannot be shared or inspected after the run.

---

A run's record shows what ran and how it ended, but documentation and debugging often need the values that went in and came out. With payload capture enabled for the steps of interest, the captured arguments and outputs are kept as plain JSON files beside the run record, ready to read, copy, or hand to another tool.

**The request** is "export this run's arguments and outputs so I can document it or debug it."

**The goal** is the captured argument and output values of a run available as plain JSON files beside the run record for documentation and debugging.

**The observable outcome** is that an engineer can read or export the captured arguments and output values of each executed step as plain JSON files beside the run record; steps without capture leave no values; the files support documentation and debugging without rerunning the flow or replacing the run record as the account of what happened.

1. With payload capture enabled, each executed step's captured arguments and output values are readable and exportable as plain JSON files beside the run record.
2. The files can be opened, copied, and handed to another tool with ordinary tools, without the engine or the code that produced the run beside them.
3. A step whose payload capture is not enabled, or that never executed, leaves no values to export.
4. Reading or exporting the values never re-executes a step; the run record remains the account of what happened.
5. The files are not a replay input and not a long-term artifact store.

**Where it fits.** The run record and the capture semantics that place these files are (Audit a run) `CP-020`; the compact per-step account is (See what a run did) `CP-024`; enabling payload capture outside the code is (Set a flow's parameters outside the code) `CP-026`.

**Where it strains.** Payload capture is optional per step, so steps without it leave nothing to export. Values use the run log's JSON projection rather than exact Python objects, so non-JSON values are not preserved exactly. The files are for documentation and debugging only: they are not replay input and not an artifact store.
