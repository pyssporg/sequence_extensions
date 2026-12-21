# IMP-055 — Flow as a run layer over the futures graph

## Intent

Serve `IMP-055`: rebuild flow so futures owns graph construction, dependency scheduling, returned-work resolution, policy override, and downstream invalidation; flow keeps audit, run identity, plan, auto-resolve, cancellation adapter, gather, and process record envelope. Rebuild internals first; the public flow API is open to simplification once the substrate works.

## Scope

Changes:

- futures: public policy override after `RecursiveFuture` construction; downstream invalidation on input or policy override across declared and returned edges; any public argument-introspection seam needed so flow derives its plan parameter surface from futures binding without private imports; any public graph seam needed so flow node handles are real futures dependencies without private futures imports. Argument binding, input override/reset, and dependency discovery stay in futures.
- flow: `@node` calls return `RecursiveFuture` directly and public `FlowNode` is dropped where practical, dependency arguments as real futures, and one root evaluation through `RecursivePool.submit`/`result`; replace the `Pass`, `_NodeBridge`, `_CompletionTracker`, run drive loop, returned-ref substitution, and failure-cause walking with thin observers over futures; drop flow's duplicated signature binding and call-layout logic (`params.py`), keeping only the plan-facing parameter surface (specs, defaults, read-only/settable rules, plan entries); keep occurrence identity, policy precedence, resolve/auto-resolve, `gather`, log/sidecars/fixed clock, process child envelope, cancellation event, and plan import/export.
- docs: a decision record plus flow and futures architecture and public-interface leaves updated in the same change as behavior lands.

Deliberately unchanged:

- run log, verdict, plan schema, or run identity do not move into futures;
- scheduler integration/HPC, replay, and new dependencies stay out;
- process workers still reject nested `@node` calls and returned live futures unless a separate IMP opens that;
- `flow-plan/3` and schema-4 log formats keep a compatible first cut; a format change needs its own deliberate migration;
- runner and GUI change only to follow flow's public API if that API moves.

## Steps

1. (Breakdown owner) Record the split decision as a decision record filed in `packages/umbrella/docs/archive/archive.zip` via `bdf archive add`, naming the owning leaves that move: `packages/flow/docs/breakdown/02-architecture/engine-internal-components.md`, `flow-public-members-and-executor-operations.md`, `flow-engine-decorators-over-the-graph-substrate.md`, and `packages/umbrella/docs/breakdown/02-architecture/components.md`. Do not rewrite current-state leaves to claim the new split before code exists.
2. [done] (Futures owner) Add public policy override on `RecursiveFuture` (`packages/futures/src/sequence_extensions/futures/recursive_future.py`, `_internal/state.py`) covering `timeout`, `retries`, `retry_delay`, and validate through `AttemptPolicy`; keep settled-input, `clear_state`, revision, and running-attempt snapshot semantics. Artifact plus tests in `packages/futures/tests/test_future.py` and public-interface/reference docs updates.
3. [done] (Futures owner) Put downstream invalidation in futures: overriding inputs or policy on a step clears cached outcomes of reverse dependents across declared and returned edges, including recorded returned edges after execution; define and test behavior for a running `Evaluation`, shared steps, `force`, and `BusyStepError`. Implemented with `_internal/invalidation.py` reverse-edge registry; tests in `packages/futures/tests/test_pool.py`; docs updated.
4. (Flow owner) Make `@node` calls return `RecursiveFuture` directly: one future per occurrence, with flow metadata (name/path/instance, plan parameter specs, policy, auto_resolve, plan overlay, records) in a flow side table keyed by future; add a public futures metadata seam only if a required lookup or serialization path cannot sit beside the future. Derive the plan parameter surface from futures argument layout/binding instead of `Params.build_param_specs`/`build_execution_call`, adding a public futures argument-introspection seam if needed. Drop public `FlowNode` where practical, or keep it as a private metadata record. Preserve occurrence identity `(name, path, instance)`, read-only/settable plan rules, and re-expansion reuse. Tests: `packages/flow/tests/test_node.py`, `test_graph.py`, `test_lazy_graph.py`, `test_persistent_futures.py`, plus `packages/futures/tests/test_arguments.py` for the introspection seam.
5. (Flow owner) Replace per-node submission with one graph evaluation: `run` submits the root future once to `RecursivePool`, observes hooks and the public `Evaluation`, maps `failure_origin` to skip/failure records, and keeps cancellation and deterministic fixed-clock log order. Remove or reduce `pass_engine.py`, `bridge.py`, the run loop in `session.py`, and `finalize.py` cause walking. Tests: `test_run.py`, `test_settle.py`, `test_bridge.py`, `test_finalize.py`, `test_cancellation.py`, `test_nested.py`, e2e golden.
6. (Flow owner) Rebase inspection and plan binding on futures: `resolve` expands only requested or `auto_resolve` nodes via `RecursiveFuture.run()`/pool primitives and marks provisional values; plan loading binds parameters through futures input override and policy through policy override after construction, with no future rebuild; `override`/`reset_overrides` delegate argument/policy mutation and downstream clear to futures, while flow keeps plan entries and read-only/settable validation. Keep `gather`, process child record replay, logging sidecars, and schema load/export/validation. Tests: `test_plan_validation.py`, `test_plan_binding.py`, `test_plan_document.py`, `test_plan_schema.py`, `test_position.py`, `test_process_*`, `test_acceptance.py`, examples.
7. (Flow, runner, and GUI owners) After the compatible internals path is green, simplify flow's public API where the new substrate makes members redundant (`FlowNode` alias if still exported, graph scheduling/invalidation surface, `construct`/`start` overlap, per-node submit alias); update runner and GUI callers, breakdown leaves, reference docs, and tests in the same change. Keep compatibility where cheap; make each public removal deliberate.
8. (Verification owner) Run the full engine and GUI suites, regenerate breakdown registers, record before/after module and line counts, delete dead scheduler modules and stale `__pycache__` entries, and close the IMP by moving durable findings into owning leaves and deleting this plan.

## Acceptance

- A flow graph is one `RecursiveFuture` dependency graph resolved by one `RecursivePool.submit`/`result` evaluation; flow no longer orders dependencies, bridges completion futures, or substitutes returned node references.
- `RecursiveFuture` exposes policy override after construction; plan loading applies policy after creation without rebuilding futures; a policy or input override clears downstream declared and returned dependent outcomes.
- Node calls return `RecursiveFuture`; public `FlowNode` is gone or reduced to a private metadata record; flow dependencies are real futures arguments.
- Future argument binding, input override/reset, dependency discovery, and parameter introspection live in futures; flow keeps only plan-facing parameter metadata and does not re-inspect signatures or rebuild calls in `params.py`.
- Existing flow contracts pass: export set (seven names before step 7 public removals, updated with callers and docs for each deliberate removal), `flow-plan/3` behavior, schema-4 log bytes under fixed clock, cancellation verdict, process isolation and record replay, six-case acceptance campaign.
- Failure condition: wrappers merely moved; flow still owns ordering or returned-work resolution; downstream invalidation leaves stale outcomes; or a contract regresses without a deliberate migration.

## Verification

- `pytest packages/futures/tests` and `pytest packages/flow/tests` pass, including e2e golden and plan tests. Current evidence (steps 2-3): `.venv/bin/pytest packages/futures/tests packages/flow/tests -q` -> 423 passed; `.venv/bin/ruff check packages tests` -> clean; futures breakdown `bdf check --strict` exit 0 (only pre-existing warnings).
- `pytest packages/gui/tests`, `pytest packages/runner/tests`, and root workspace suite pass after public API changes.
- `pytest packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests packages/umbrella/tests --cov` keeps the engine coverage target.
- `ruff check packages tests` is clean.
- `bdf check --strict`, `bdf node-size --strict`, and `bdf registers` pass from `packages/umbrella/docs/breakdown`; check output plus updated decision record prove the docs change.
- `wc -l` before/after on flow scheduler modules and a search showing no flow-owned dependency bridge in flow execution code prove the substrate moved.

## Stop condition

Stop and re-plan if policy override or downstream invalidation cannot be added to futures without a broader public-surface or outcome-contract rewrite, if running-evaluation invalidation conflicts with futures once-only outcome and claim rules, if plan binding or auto-resolve still requires a flow-owned scheduler, or if the removal test fails because flow scheduler code does not materially shrink after step 5.
