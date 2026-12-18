---
title: Planning
summary: The planning journeys — see and tune a flow plan before anything runs, then export it as JSON text for an external diff
---

# Planning

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-031** [See a flow before it runs](see-a-flow-before-it-runs.md) — The complete pre-run shape — steps, run order, copies, dependencies, and policy — as one plan; nothing executed and no run record written
- **CP-032** [Extract what a flow can be tuned with](extract-what-a-flow-can-be-tuned-with.md) — Superseded by CP-031; the surviving owner is the pre-run view of the flow's shape and run order
- **CP-033** [Override an input for one node occurrence](override-an-input-for-one-node-occurrence.md) — A change can be aimed at the one call the operator means while values the code writes explicitly keep winning
- **CP-034** [See an override's effect before the run](see-an-override-s-effect-before-the-run.md) — Comparing the current plan with the same flow's plan carrying a change shows every reached step's old and new value and the steps left unchanged
- **CP-035** [Diff two plan exports](diff-two-plan-exports.md) — A reviewer can export two plans as text and compare them with an ordinary diff tool; the product provides the plans, not the comparison
- **CP-086** [See the settable inputs of a flow before a run](see-the-settable-inputs-of-a-flow-before-a-run.md) — The operator can see every settable input on the flow and each step with its type, whether it is required, and its default; a value supplied by another step is not settable
<!-- pb:index:end -->
