# IMP-056 — Remove duplicated flow state and graph mechanics

## Intent

Make futures the sole owner of the future, graph, outcome, returned-work, parameter, policy, and attempt state that flow currently re-derives. This serves IMP-056: flow becomes an audit and plan run layer over the futures substrate, not a second graph engine. `flow-plan/3`, schema-4 logs, and the six public names remain compatible.

## Scope

Changes: flow internals that mirror futures state; flow/futures boundary documentation; the cross-layer decision record; public member review for `FlowGraph`; the tests that pin the contract and the duplication.

Deliberately unchanged: the run-log schema, `flow-plan/3`, the six flow public names, GUI behaviour, audit semantics, process child record replay, `save_payloads` semantics, and the futures public surface. Cancellation semantics follow `DR-024`; `IMP-057` owns cancellation behavior and its regression coverage. No new futures surface is added unless implementation proves an existing public surface insufficient for a named promised outcome; that proof stops the plan and writes a new decision.

## Steps

1. Owner (architecture): correct DR-023 and align INFO-003, INFO-011, INFO-054, INFO-059, and INFO-061 to the futures-owns/flow-observes boundary, retaining flow plan, audit, and run-coordination state. Artifacts: decision record, updated leaves, regenerated registers.
2. Owner (flow): replace flow-local outcome derivation with a thin audit projection over futures public outcomes and failure origins; support direct `run()` paths through public `result`/`exception`/`failure_origin` reads because `on_resolved` fires only for pool evaluations. Reduce `Finalize` to records, verdict, process replay, and log mapping. Artifacts: `_internal/execution/outcome.py`, `_internal/graph.py`, `_internal/execution/finalize.py`, focused finalize/run tests.
3. Owner (flow): remove `_return_refs` and returned-result scans; read futures `returned_dependency` and `RecursiveGraph.shape()`/`snapshot()` edges. Retain flow's gather container slotting, shape reconstruction, audit metadata, and process live-future checks; futures owns direct returned futures and `unpack`, while bare containers stay opaque. Artifacts: `_internal/graph.py`, `_internal/execution/pass_engine.py`, `_internal/executor.py`, returned-work and gather tests.
4. Owner (flow): derive signature descriptors, current invocation values, and raw slots from futures public introspection (`describe_call`, `describe_parameters`, `parameters`, `arguments`) and mutate through public override calls. Retain flow plan baselines, `overridden`/`plan_bound`, read-only/settable rules, and document projections; do not replace flow reset semantics with futures construction reset or rebuild variadics from descriptors alone. Artifacts: `_internal/params.py`, planning binding/resolution, plan-binding and plan-document tests.
5. Owner (flow): consume `AttemptPolicy` and public policy override calls for effective attempt values and runtime validation. Retain sparse policy layer presence, precedence/provenance, plan-schema mapping, `save_payloads`, and `auto_resolve`; remove copied futures rules and defaults only where futures is canonical. Artifacts: `_internal/policy.py`, `_internal/node_policy.py`, `_internal/execution/node_future.py`, policy and schema tests.
6. Owner (flow): take attempt ordinal, status/error, and monotonic duration from futures `on_attempt`; retain flow UTC timestamps, worker labels, run/occurrence/path/parent identity, arguments/results, policy provenance, child replay, and ordered logs. Under the uniform policy, delegate owned active and pending execution cancellation to `Evaluation.cancel()` and delete occurrence-level fan-out. Artifacts: `_internal/execution/attempt.py`, `pass_engine.py`, and attempt/projection/log tests. `IMP-057` owns futures exact-entry cancellation, `session.py` behavior, active-process coverage, and cancellation race/rerun tests.
7. Owner (futures/flow): retain canonical `FlowGraph` occurrence registry/identity and flow-owned inspection views (`nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes`, `FlowNode.params/policy`, `auto_resolve`). Rebase `dependents` on futures `GraphShape.dependents` or remove it only with its example/test contract updated; do not strip flow members merely because futures owns graph shape. Artifacts: `_internal/graph.py`, exports/examples tests, inspection leaf if the member set changes.
8. Owner (verification): run the engine and GUI suites, `ruff`, `bdf check --strict`, and `bdf node-size --strict`; move any durable findings to owning leaves, then move IMP-056 to implemented and delete this plan. Artifacts: verified leaves, implemented IMP, clean registers.

## Acceptance

- Flow stores no duplicate futures outcomes, returned-work edges, current invocation state, effective policy state, independently derived attempt numbering, or occurrence-level cancellation fan-out. Flow retains plan baselines/provenance, sparse policy layers, audit enrichment, gather/auto_resolve, and run acceptance/verdict; every remaining field names a flow-only promise.
- Flow crosses into futures through public names only, never `_internal` or private methods; missing futures capability is treated as a stop condition, not an invitation to reach deeper.
- The six public flow names, `flow-plan/3`, schema-4 records, and active-process cancellation semantics remain compatible; any public member removal is named in the plan, decision, and docs before code lands.
- Inspection, plan override, returned work, gather, process mode, and log completeness contract tests pass; cancellation behavior and active-process cancellation coverage pass under `IMP-057`; no second tracking surface or plan residue remains.
- Owning leaves state the resulting boundary honestly, distinguishing canonical flow state from transient projections.

## Verification

- `pytest packages/futures/tests packages/flow/tests packages/runner/tests packages/umbrella/tests -q`
- `pytest packages/gui/tests -q`
- `ruff check packages tests`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf check --root packages/umbrella/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf check --root packages/flow/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf node-size --root packages/umbrella/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf node-size --root packages/flow/docs/breakdown --strict`
- `git diff --stat` confirms only the intended source, tests, and breakdown files changed.

## Stop condition

Stop and re-plan if implementation requires a new public futures surface, a run-log or `flow-plan/3` schema change, a second execution model, or a change outside flow/futures/umbrella that the user has not authorized. Stop and ask when a public `FlowGraph` member has no identifiable inspection/run use case but removal would break a caller outside this repository.
