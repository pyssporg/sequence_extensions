---
title: Implemented improvements
summary: Completed improvement records that explain shipped changes while leaving current state to the owning layers.
---

# Implemented improvements

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **IMP-040** [Separate the flow graph from the executor](separate-the-flow-graph-from-the-executor.md) — A flow graph value, a flow executor service, seven public names, a graph-only plan, cooperative run cancellation, and external comparison
- **IMP-042** [Reframe graph as a futures library](reframe-graph-as-a-futures-library.md) — Rename the second distribution to futures, publish eleven names, and move the generic future mechanics down from flow
- **IMP-043** [Flow executor operations and cancellation](flow-executor-operations-and-cancellation.md) — The seven FlowExecutor operations, their contracts, and cooperative run cancellation
- **IMP-044** [Flow plans, exports, and retired entry points](flow-plans-exports-and-retired-entry-points.md) — The flow-plan/3 document shape, exports, executor precedence, external comparison, and retired entry points
- **IMP-045** [Flow campaign example definitions](flow-campaign-example-definitions.md) — The shared prepare, expand, train, evaluate, and campaign node definitions used by the flow examples
- **IMP-046** [Inspect and control a flow before a run](inspect-and-control-a-flow-before-a-run.md) — Examples that resolve a marked inspection frontier and open one chosen node
- **IMP-047** [Re-inspect and save or load an inspection plan](re-inspect-and-save-or-load-an-inspection-plan.md) — Examples that override and reset a fan-out parameter and round-trip an inspection plan
- **IMP-048** [Execution, cancellation, and planning coverage examples](execution-cancellation-and-planning-coverage-examples.md) — Worked examples for recording a run, cancelling a run, and exporting a value-bearing plan
- **IMP-049** [Pool, process, and application-boundary coverage examples](pool-process-and-application-boundary-coverage-examples.md) — Worked examples for shared pools, process workers, the headless run API, the runner, and the GUI
<!-- pb:index:end -->
