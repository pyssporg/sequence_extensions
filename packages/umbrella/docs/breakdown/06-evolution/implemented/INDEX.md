---
title: Implemented improvements
summary: Completed improvement records that explain shipped changes while leaving current state to the owning layers.
---

# Implemented improvements

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **IMP-026** [Reject unknown node parameter names](reject-unknown-node-parameter-names.md) — A parameter name the node signature does not accept fails at plan binding or override time instead of reaching the body or being swallowed by **kwargs
- **IMP-040** [Separate the flow graph from the executor](separate-the-flow-graph-from-the-executor.md) — A flow graph value, a flow executor service, seven public names, a graph-only plan, cooperative run cancellation, and external comparison
- **IMP-041** [Attest the graph acceptance claims](attest-the-graph-acceptance-claims.md) — Graph-level overlap and bound, deterministic traversal, cycle rejection, exception identity and wrapping, the dependency predicate, and busy-step ownership, each attested in the futures suite
- **IMP-042** [Reframe graph as a futures library](reframe-graph-as-a-futures-library.md) — Rename the second distribution to futures and move generic future mechanics down from flow; the later overhaul settles it on three public Recursive* surfaces with RecursivePool
- **IMP-043** [Flow executor operations and cancellation](flow-executor-operations-and-cancellation.md) — The seven FlowExecutor operations, their contracts, and cooperative run cancellation
- **IMP-044** [Flow plans, exports, and retired entry points](flow-plans-exports-and-retired-entry-points.md) — The flow-plan/3 document shape, exports, executor precedence, external comparison, and retired entry points
- **IMP-045** [Shared flow campaign graph definitions](flow-campaign-example-definitions.md) — The shared prepare and expand node definitions used by the flow examples
- **IMP-046** [Inspect a flow before a run](inspect-and-control-a-flow-before-a-run.md) — Example that resolves a marked inspection frontier before any run log is written
- **IMP-047** [Re-inspect a flow with new parameters](re-inspect-and-save-or-load-an-inspection-plan.md) — Example that overrides and resets a fan-out parameter and checks the fan-out count
- **IMP-048** [Execution and cancellation coverage examples](execution-cancellation-and-planning-coverage-examples.md) — Worked examples for recording a run and cancelling a run
- **IMP-049** [Pool, process, and application-boundary coverage examples](pool-process-and-application-boundary-coverage-examples.md) — Worked examples for shared pools, process workers, the headless run API, the runner, and the GUI
- **IMP-050** [Planning and plan-edit coverage example](planning-and-plan-edit-coverage-example.md) — Worked example for exporting a value-bearing plan and overriding an expand parameter
- **IMP-051** [Train, evaluate, and campaign entry point definitions](train-evaluate-and-campaign-entry-point-definitions.md) — The train, evaluate, campaign, and campaign_auto node definitions used by the flow examples
- **IMP-052** [Control what a flow inspection executes](control-what-a-flow-inspection-executes.md) — Example that opens one chosen node while other bodies stay unexecuted
- **IMP-053** [Save and load an inspection plan](save-and-load-an-inspection-plan.md) — Example that exports, checks, and reloads an inspection plan for a full run
- **IMP-054** [Flow graph and executor split example](flow-graph-and-executor-split-example.md) — Worked example that constructs, resolves, overrides, exports, and runs a flow graph through the executor
- **IMP-055** [Flow as a run layer over the futures graph](flow-as-a-run-layer-over-the-futures-graph.md) — Flow reuses futures for graph scheduling, policy override, and downstream invalidation; flow keeps audit, plan, identity, and adapters
- **IMP-056** [Remove duplicated flow state and graph mechanics](remove-duplicated-flow-state-and-graph-mechanics.md) — Flow now projects futures-owned runtime state for audit, with bounded flow-owned construction, plan, policy, and record state
- **IMP-057** [Pin cancellation scope, timing, and audit semantics](pin-cancellation-scope-timing-and-audit-semantics.md) — Implemented futures-owned cancellation, consistent flow verdicts and records, and nonblocking per-graph run exclusion
<!-- pb:index:end -->
