---
id: CP-055
type: capability
title: Save an inspection as a baseline
summary: Keep the chosen inspection scope and parameters for a later run
date: 2026-12-09
status: current
---

# Save an inspection as a baseline

## Purpose

The program author deciding a later run reuses an inspection uses this capability to save it; without it, the chosen scope and parameters are lost.

---

A caller saves the inspected plan with the bodies allowed to run during inspection and the chosen parameter values, so a later inspection or run starts from it.

**The request** is "keep this inspection as the baseline."

**The goal** is to reproduce the chosen scope without deciding every node again.

**The observable outcome** is a plan carrying the effective inspection scope and parameters; it carries no provisional values, and a later run executes every node.

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045`, (Control what an inspection may execute) `CP-049`, and (Re-inspect a flow with new parameters) `CP-051`; the browser export is (Save a plan edit) `CP-043`.

**Where it strains.** A saved plan can drift from the code, and an unresolved node stays unresolved in it.
