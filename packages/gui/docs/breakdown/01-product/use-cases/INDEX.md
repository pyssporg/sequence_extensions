---
title: GUI use cases
summary: The browser realization of core use cases and the simple plan view
---

# GUI use cases

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-038** [See the plan as a graph](see-the-plan-as-a-simple-graph.md) — The plan's steps, dependencies, inputs, and policy are readable as a graph; inner work stays hidden until a selected node is resolved into provisional values
- **CP-062** [Watch a run while it runs](watch-a-run-while-it-runs.md) — Attempts appear while the run continues, not only at the end
- **CP-083** [Pick a flow to run](pick-a-flow-to-run.md) — Choose a project flow and its starting point without typing an import path
- **CP-084** [Set a run's inputs in the browser](set-a-runs-inputs-in-the-browser.md) — Set flow inputs and step values the plan exposes without editing code; code-bound values stay protected
- **CP-085** [Start a run and read its verdict](start-a-run-and-read-its-verdict.md) — Start a prepared plan and read how it went, including result, duration, and run log location
- **CP-086** [Tune per-node policy for one plan occurrence](tune-per-node-policy-for-one-run.md) — Change policy fields for one occurrence in the current plan, not the code or its siblings; the edit stays in the plan until it is replaced
- **CP-087** [Cancel a running job](cancel-a-running-job.md) — Stop one running job and keep the attempts already shown; the server and other jobs continue
<!-- pb:index:end -->
