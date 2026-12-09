---
id: CP-037
type: capability
title: Choose which flow to run
summary: Pick the target when a module defines several node functions
date: 2026-11-12
status: current
---

# Choose which flow to run

## Purpose

The operator choosing among several flows in one module uses this capability
to name the target explicitly; without it, Evaluate cannot know which flow the
preview describes.

---

When a module holds several flows the operator picks the target from the node
list after clicking the module in the project file tree (expanding directories
as needed); when exactly one node exists, it is used without a choice.
Selection is external to the plan.

**The request** is "run the flow I mean from this module, or use its only
node."

**The goal** is no doubt about which flow the preview describes.

**The observable outcome** is that a flow selector lists the module's flows;
with one node, Evaluate proceeds on its own, and the choice is never written
into the plan.

**Where it fits.** This sits between loading a module
(Find and load a flow and its plan) `CP-036` and previewing it
(See the graph before anything runs) `CP-038`.

**Where it strains.** Several flows and no selection stop Evaluate with an
error that lists the available flows.
