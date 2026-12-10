---
title: Planning
summary: The planning journeys — see and tune a flow plan before anything runs, then export it as JSON text for an external diff
---

# Planning

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-031** [See a flow before it runs](see-a-flow-before-it-runs.md) — The complete pre-run shape, how many copies of each step run, and the input values, as one plan; nothing executed and no run record written
- **CP-032** [Extract what a flow can be tuned with](extract-what-a-flow-can-be-tuned-with.md) — A stable list of every input the flow and its steps accept, which are required, and what each defaults to
- **CP-033** [Override an input for one node occurrence](override-an-input-for-one-node-occurrence.md) — A change can target the one call the operator means, or every call of that step name; values the code writes explicitly keep winning
- **CP-034** [See an override's effect before the run](see-an-override-s-effect-before-the-run.md) — A before/after view — which steps a change reaches and what each receives — from producing the plan again and comparing the two plans
- **CP-035** [Diff two plan exports](diff-two-plan-exports.md) — A reviewer can export two plans as text and compare them with an ordinary diff tool; the engine provides the plans, not the comparison
<!-- pb:index:end -->
