---
id: IMP-056
type: imp
title: Remove duplicated flow state and graph mechanics
summary: Flow reimplements futures-owned outcomes, returned-work edges, parameters, policy rules, and graph bookkeeping; consolidate ownership before extending futures
date: 2026-12-22
status: selected
---

# Remove duplicated flow state and graph mechanics

## Purpose

The maintainer choosing what the flow engine owns uses this item to bound removal of duplicated futures state and mechanics; without it, flow keeps two sources of truth for outcomes, edges, parameters, and execution bookkeeping.

---

Flow still holds duplicated futures-owned state and mechanics. The earlier flow architecture assigned outcome derivation and failure-cause resolution to flow and listed graph members beyond inspection; that made duplication contractual. The aligned leaves now define futures ownership and flow-only projections; code must catch up without deleting flow's genuine plan, audit, and run-coordination state.

| Area | Flow keeps | Futures owner | Action |
|---|---|---|---|
| Outcomes | status/error/origin | outcome, origin | transient projection |
| Returned work | _return_refs, result scans | returned edges | delete scans |
| Parameters, policy | copied values/rules | arguments, policy | keep plan layers |
| Execution | numbering, run verdict | attempts, scope cancel | delete fan-out |
| Public graph | occurrence/graph views | graph shape | keep registry; review views |

Evidence:
- Outcomes: flow `packages/flow/src/sequence_extensions/flow/_internal/graph.py:63-116`, `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:32-103`; futures `packages/futures/src/sequence_extensions/futures/recursive_future.py:200-212`, `packages/futures/src/sequence_extensions/futures/_internal/resolution.py:28-38`.
- Returned work: flow `packages/flow/src/sequence_extensions/flow/_internal/graph.py:19-51`; futures `packages/futures/src/sequence_extensions/futures/recursive_future.py:151-155`, `packages/futures/src/sequence_extensions/futures/recursive_graph.py:203-238`.
- Parameters and policy: flow `packages/flow/src/sequence_extensions/flow/_internal/params.py:15-61`, `packages/flow/src/sequence_extensions/flow/_internal/policy.py:7-62`; futures `packages/futures/src/sequence_extensions/futures/recursive_future.py:136-198`, `packages/futures/src/sequence_extensions/futures/_internal/policy.py:7-63`.
- Execution: flow `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:71-165`, `packages/flow/src/sequence_extensions/flow/_internal/execution/attempt.py:20-54`, `packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:158-182`.

Futures must be the sole owner of future, graph, outcome, returned-work, current invocation, effective attempt policy, attempt execution state, and exact step/evaluation cancellation. Flow keeps occurrence identity and registry, plan baselines and read-only/settable rules, sparse policy layers and provenance, `auto_resolve`, gather shape reconstruction, audit timestamps/worker/identity fields, process-record replay, `save_payloads`, and run cancellation acceptance, verdict, and complete record. A futures extension requires a named promised outcome and proof that no existing public surface suffices. Extra `FlowGraph` members stay public only while a flow or inspection use case needs them; canonical occurrence state is not a duplicate graph view.

Lessons learned: the duplication survived because architecture assigned it to flow, so code cleanup without updating the owning leaves will recreate it. Flow's run record, plan, identity, and process envelope are genuine value and must stay. Under the uniform policy, `Evaluation.cancel()` owns exact active and pending evaluation entries, so flow's occurrence-level cancellation fan-out is duplicate coordination. Public surface can exceed consumer need, and a tiny helper duplicate is not enough reason to grow futures.

- Done when: flow stores no duplicate outcomes, returned-work edges, current invocation values, effective policy state, independently derived attempt numbering, or occurrence-level cancellation fan-out; flow retains plan baselines/provenance, audit enrichment, gather/auto_resolve, and run acceptance/verdict; every remaining field serves a flow-only promise; owning leaves and a cross-layer decision record are updated; public graph members are reviewed against occurrence identity and inspection use cases; contract tests cover inspection, plan override, returned work, gather, process mode, and log completeness; and no separate tracker or plan residue remains.
- Depends on: the current six-name surface and `flow-plan/3`/schema-4 baseline recorded by `IMP-055`; `DR-024` owns uniform cancellation semantics and `IMP-057` owns cancellation behavior and its regression coverage; the plan now governs implementation.
- Next: land the ownership alignment and cleanup in the reviewed order named in the plan without duplicating `IMP-057` cancellation work.
