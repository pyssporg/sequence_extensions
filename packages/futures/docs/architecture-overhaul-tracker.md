# Futures Architecture Overhaul — Work Tracker

Status: implementation complete; full workspace verification passed.
Updated: 2026-12-22
Scope: `packages/futures` (`sequence_extensions.futures`), plus consumer migration in `packages/flow`, `packages/umbrella`, and workspace docs/tests.

This is a working tracker outside the breakdown store. Product promises remain owned by `packages/futures/docs/breakdown/01-product/use-cases/`; update the relevant `CP-xxx` leaf whenever a promise changes.

## Objective

Replace the entangled `RecursiveFuture` / `RecursivePool` / `shape` / `mechanics` implementation with a small, explicit architecture built around three public surfaces, with a shared `Recursive` naming prefix:

| Surface | Public type / module | Owns | Never does |
|---|---|---|---|
| future | `RecursiveFuture` — `recursive_future.py` | One step: definition, inputs/overrides, policy, hooks, direct run, raw outcome, step inspection/cancellation, run-state clearing | Traverse or schedule a graph, resolve returned work, hold pool state |
| graph | `RecursiveGraph` — `recursive_graph.py` | Relationships: one traversal kernel, deterministic order, shape/edges, validation, failure-origin diagnosis | Execute, mutate, cancel, resolve |
| pool | `RecursivePool` — `recursive_pool.py` | Evaluation: bounded workers, per-evaluation entries, returned-work resolution, failure isolation, reuse/rerun, force, evaluation cancellation | Own step definitions/inputs or graph policy |

Helper types stay unprefixed (`AttemptPolicy`, `GraphShape`, `Edge`, `FailureOrigin`, `Evaluation`, errors). Dependency direction: **core ← future ← graph ← pool**. No reverse imports.

## Locked Decisions

- [x] **Backward compatibility is not a goal. Scrap the old interface.** Do not add compatibility shims, deprecation aliases, or old module paths. Keep only what the new surface design needs.
- [x] **Naming and module paths.** Common `Recursive` prefix on classes and modules: `RecursiveFuture` / `recursive_future.py`, `RecursiveGraph` / `recursive_graph.py`, `RecursivePool` / `recursive_pool.py`. Helper types are unprefixed.
- [x] **Migrate consumers as part of the overhaul.** `flow` is the only runtime consumer of futures and must move to the new surface API. `umbrella` re-exports follow the new facade. Futures must never import or know about a higher-layer consumer.
- [x] **Three public surfaces are the target.** `mechanics` and `shape` must not remain separate public surfaces; fold shape into `graph` and remove the generic `mechanics` helpers from the public API.
- [x] **One owner per state.** Steps hold definition/inputs/raw outcome state; evaluations hold per-evaluation scheduling/resolution/cancellation state; graph is read-only. No per-pool state on nodes and no shared cross-pool resolution state.
- [x] **Explicit raw vs resolved outcomes.** A step's raw outcome (possibly containing futures) is distinct from a pool-evaluated, fully resolved outcome.
- [x] **One traversal and one attempt engine.** All traversal/validation/shape/diagnosis uses one graph kernel. Direct step execution and pool node execution share one retry/timeout/observer/settlement pipeline with thread/process backends.
- [x] **No monkey-patching and no CPython `Future` internals.** Remove import-time class mutation and private `_state`/`_condition` manipulation in favor of explicit state/outcome handling.
- [x] **Evaluation concurrency: reject busy steps, whole pool evaluation only.** A pool evaluation claims steps as it reaches them; if a step is already owned by another pool evaluation, the later whole evaluation is rejected at that point. On rejection it cancels its own pending work, releases pending claims, lets already-running work finish without preemption, and keeps already-settled results. No preflight scan and no shared in-flight work. Direct `run()` does not claim steps and may overlap a pool evaluation.
- [x] **Direct run input availability: fail fast.** Direct `run()` requires plain values or value outcomes; a future input that is pending, failed, or cancelled is unavailable and raises an unavailable-input error without running the body. The pool, not direct run, resolves future dependencies.
- [x] **Failure-origin lifetime: current outcome only.** Clearing step state, overriding/resetting an input, or starting a new execution invalidates the stored outcome and its origin; graph lookup keeps no history.
- [x] **Remove both generic helper surfaces.** `normalise_exception` becomes private core behaviour used by outcome/settlement/process transport plus a flow-private helper for flow's own catches. `resolve_containers` leaves futures and becomes flow `Gather`'s private structural substitution walk. Delete unused `ErrorValue`. No public mechanics helper remains.
- [x] **Flow uses public surfaces only; no manual settle API.** Drop `execute` and `settle_exception`. Flow inline-runs steps with future `run()`, uses the pool for graph evaluation, and owns its own DAG/state/log/serialization. Graph validation stays generic over caller-supplied dependency lookup so flow can validate its own nodes. Dispatch failure and returned-work timeout are flow-level outcomes, not manual mutations of a future.
- [x] **Zero runtime dependencies, Python >= 3.11, standard library only.**

No open design decisions remain.

## Target State

### Core

- [x] Step definition/spec: callable, signature layout, declared inputs, policy, hooks, name/display metadata, dependency declarations derived from argument positions.
- [x] Mutable input state: per-occurrence overrides and input resets, revision tracking; distinct from run-state clearing and its generation/epoch guard.
- [x] Raw outcome model: value, failure, cancellation, attempt reports, returned-dependency metadata, observable status transitions.
- [x] Shared step-execution engine: inline/direct and pool use; retries/backoff/per-attempt timeout; observer safety; exactly-once settlement; thread and process backends; cancellation semantics.
- [x] Single graph kernel: postorder walk, cycle detection, duplicate identities, declared edges, recorded returned edges; generic caller-supplied dependency lookup for non-future nodes.
- [x] Evaluation model: per-evaluation node entries, busy-step ownership claims, dependency callbacks, resolved values, returned-work expansion, failure propagation, cancellation token, stale-settlement rejection.
- [x] Reuse/cache gate: input revision + dependency/fingerprint comparison; cache owned outside node private fields; clear-state/input changes invalidate stale entries.

### Surface 1 — future (`RecursiveFuture`)

- [x] Direct fresh run of one step; exact raw body result; no graph scheduling and no returned-work resolution.
- [x] Direct run accepts only plain values/value outcomes; pending, failed, or cancelled future inputs raise unavailable-input error with body unrun.
- [x] Wait/inspect/cancel step outcome without rerunning; timeout does not stop work.
- [x] Per-attempt retry/timeout/delay policy and attempt reports; validation before work.
- [x] Observers for start/failure/settlement; observers cannot alter the run.
- [x] Overwrite/reset one input of one occurrence; restore baseline; siblings unaffected.
- [x] Pass a future as input: declared dependency only; nothing starts.
- [x] Clear stored run state; late settlement blocked; does not stop work, release capacity, or touch inputs/edges.

### Surface 2 — graph (`RecursiveGraph`)

- [x] Read-only graph retrieval from node(s): nodes, deterministic order, roots, connections, dependents, duplicate names preserved.
- [x] Shape view (`Edge`, `GraphShape`, snapshot/render) owned by graph; includes recorded returned edges when known; snapshots are not live.
- [x] Validation rejects declared cycles; supports caller-supplied dependency lookup; returned-work cycles remain evaluation-time failures.
- [x] Failure-origin query from a node that did not run to the failed step/error; traverses cancelled intermediates and returned work; direct cancellation has no origin; origin valid only while the outcome is current.
- [x] No graph static methods, privacy-reaching shape code, or node-side BFS.

### Surface 3 — pool (`RecursivePool`)

- [x] Bounded dependency-order evaluation; shared node once per evaluation; only reachable nodes.
- [x] Whole evaluation rejects when it reaches a step already owned by another pool evaluation; cancels its pending work, lets running work finish, keeps settled results; direct `run()` does not claim steps.
- [x] Root and input returned work resolved; returned-work cycles fail visibly.
- [x] Failure reaches caller unchanged; dependents cancelled transitively and never run; independent work continues.
- [x] Control re-evaluation of a graph; unchanged work reused; stale results cannot overwrite.
- [x] Force a one-time full-chain rerun without changing inputs, limits, observers, or relationships.
- [x] Cancel exact pending and active entries owned by one evaluation, including returned work; direct runs, plain caller futures, and other evaluations remain untouched. Claims outlive logical cancellation until abandoned bodies exit.

### Consumers, cleanup, docs

- [x] Migrate `packages/flow` to public surfaces only: replace `execute`/`settle_exception`; flow owns its DAG state, serialization, dispatch-failure and timeout outcomes; move helper logic locally.
- [x] Update `packages/umbrella` facade re-exports and workspace contract tests.
- [x] Remove obsolete modules/aliases/static helpers: old public `mechanics` path, separate public `shape` path, monkey-patched traversal methods, undocumented node/pool hooks, private-state reaches, `ErrorValue`.
- [x] Update `packages/futures/docs/reference.md`, package docs, CHANGELOG/changelog claims, and use-case leaves changed by locked decisions.
- [x] Remove obsolete tests for removed interfaces; add behavior tests for new surfaces.

## Work Phases

### Phase 0 — Lock design and baseline

- [x] Resolve all open decisions above (recorded in tracker and affected use-case leaves).
- [x] Produce API sketch for the three `Recursive*` surfaces and internal module map.
- [x] Build a use-case-to-contract-test matrix covering CP-066, CP-088, CP-089, CP-090, CP-092, CP-093, CP-097, CP-105.
- [x] Record current behavioral baseline for tests that survive the interface change.
- [x] Confirm `flow` migration order and umbrella impact.

### Phase 1 — Core and future surface

- [x] Implement step spec/input/revision/generation and raw outcome model.
- [x] Consolidate argument layout/dependency discovery/override/reset.
- [x] Implement the shared attempt engine and thread/process backends; retire duplicated retry loops and private Future manipulation.
- [x] Implement future surface operations, including direct input availability checks, clear-state, and stale-settlement guard.
- [x] Tests for CP-066, CP-089, CP-090, CP-092, CP-093; include pending/failed/cancelled input refusal.

### Phase 2 — Graph surface

- [x] Implement the single graph kernel and projections, including generic dependency lookup.
- [x] Move shape types/rendering/validation under graph; expose returned-edge metadata through a public read model.
- [x] Implement failure-origin metadata/query with current-outcome lifetime; cover cancelled intermediates and returned work.
- [x] Remove monkey-patching and duplicate walks.
- [x] Tests for CP-088, CP-105.

### Phase 3 — Pool surface

- [x] Implement `RecursivePool` and per-evaluation state with isolated cancellation/result ownership.
- [x] Implement busy-step ownership and whole-evaluation rejection on conflict, with pending cancellation, running completion, settled results kept; direct runs unclaimed.
- [x] Implement bounded scheduling, dependency failure propagation, and evaluation cancellation.
- [x] Implement returned-work resolution and evaluation-time wait-cycle detection.
- [x] Implement reuse/comparison gate, selective rerun, clear-state invalidation, and one-time force.
- [x] Tests for CP-066, CP-092, CP-097, including busy-step rejection, concurrent-evaluation, and stale-settlement scenarios.

### Phase 4 — Consumer migration and removal

- [x] Migrate `flow` to the new public surfaces and behavior; remove manual settlement/execute hooks; update flow tests/examples.
- [x] Move `resolve_containers` into flow `Gather`; add flow-private exception normalisation for flow-owned catches.
- [x] Update `umbrella` exports/tests.
- [x] Delete old interface modules/aliases and old docs claims.
- [x] Update breakdown leaves where decisions changed promises.
- [x] Run full workspace verification and inspect the diff for generated artifacts.

## Verification / Done Criteria

- [x] No backward-compatibility shims or old public interface left in `packages/futures`.
- [x] `packages/futures` public facade exposes only the intended `Recursive*` surface types/helpers/errors/values; no `mechanics`/`shape` fourth surface.
- [x] Public modules are `recursive_future.py`, `recursive_graph.py`, `recursive_pool.py`; helper types unprefixed.
- [x] Import boundary holds: future does not import graph/pool; graph does not import pool; no consumer imports `_internal`.
- [x] One traversal kernel and one step attempt engine are the only implementations of those behaviors.
- [x] No per-pool/evaluation state on nodes; no cross-evaluation shared mutable resolution state.
- [x] `flow` imports no futures internal or removed hooks; uses only the three surfaces.
- [x] No public `mechanics` helpers; `resolve_containers` lives privately in flow; `ErrorValue` removed.
- [x] All 8 active futures use cases have tests tied to their `CP-xxx` ids.
- [x] `pytest packages/futures/tests` passes.
- [x] `pytest packages/flow/tests` passes (and other workspace tests affected by umbrella/flow migration).
- [x] Full workspace suite command from `AGENTS.md` passes; `ruff check packages tests` passes.
- [x] Generated artifacts are outside the diff; working tree shows only intended files.

## Risks / Watch Items

- Returned-work resolution and stale-settlement races are the hardest semantics; define eval-local state and commit guards before writing the pool.
- Process execution must preserve real timeout/kill behavior while sharing the attempt policy/reporting pipeline with threads.
- Busy-step rejection is evaluated only when the step is reached; a rejected evaluation may have already settled independent work, which remains settled.
- Direct `run()` is intentionally unclaimed and may overlap a pool evaluation of the same step; commit guards must prevent stale direct outcomes from overwriting newer state.
- Flow's dispatch-failure and returned-work timeout cases had no public future equivalent; keep them as flow-level outcomes, not hidden settlement mutations.

## Post-Implementation Evaluation

Status: initial overhaul, follow-up internal restructure, and flow bridge cleanup complete and verified.

Evidence:
- Full workspace suite: `612 passed`; engine coverage `91.45%` (target 90%); `ruff check packages tests` clean; `git diff --check` clean.
- Futures package tests: 46 tests covering all active use cases; package-level coverage is thinner in internals: `_internal/arguments.py` 59%, `recursive_pool.py` 77%, `_internal/engine.py` 86%, `recursive_graph.py` 88%.
- Architecture-health proxy report on `packages/futures/src`: 2 components (`futures`, `futures/_internal`), `entanglement_ratio: 1.0`, `components_in_cycles: 2` — an AST import-level cycle caused by `_internal/child.py:40` lazily importing public `RecursiveFuture` (not a runtime cycle).

Verdict: public surface overhaul succeeded; no further public redesign needed. The next worthwhile work is an internal restructuring pass around state ownership, evaluation decomposition, and callback/ordering safety.

### Follow-up Candidates

- [x] **Extract the internal evaluation engine from `recursive_pool.py`.** The file was 638 lines and owned `_Entry`, `_PlainResolution`, `Evaluation`, resolution, wait graph, claims, busy rejection, cancellation, and `RecursivePool`. Evaluation internals now live in `_internal/evaluation.py`; `recursive_pool.py` is a 90-line public facade with `LIVE_POOLS`, atexit, `__all__`, `Evaluation` re-export, and pool worker ownership. Priority: high.
- [x] **Make step settlement atomic.** Engine settled the raw outcome before node metadata was recorded, so callbacks could observe done before `returned_dependency`, revision signatures, or origin were updated. `_internal/state.py` now owns `StepState` and guarded commit/settle operations; metadata and Outcome cell commit under one lock, callbacks deliver after consistency. Stale settlements still complete old outcomes without clobbering current metadata. Priority: high.
- [x] **Tighten callback and lock behavior.** `Outcome` separates public callbacks (exception-isolated) from internal handlers (failures surfaced). Evaluation defers outcome delivery and worker submission until after releasing its `RLock`; rejection/failure clean pending entries, while operator cancellation uses exact active/pending entries and releases active claims only at physical idle. Pool locking does not wrap force-cancel/record operations. Priority: high/medium.
- [x] **Harden the public surface.** Removed unused `Evaluation.outcome_for()`; `RecursiveFuture.arguments`/`.dependencies` are read-only snapshots backed by `StepState`; `AttemptPolicy` validation helpers are private (`resolve` remains public for the step surface). Priority: medium.
- [x] **Break the `_internal` ↔ public import cycle.** Added `_internal/core.py` (`FutureBase`, shared `FailureOrigin`) inherited by `RecursiveFuture`; `_internal/child.py` checks the internal base plus `concurrent.futures.Future`. No `_internal` module imports a public futures module. Priority: medium.
- [x] **Extract flow's private node bridge and completion-driven wait.** Flow now owns `_internal/execution/bridge.py` (`_CompletionTracker`/`_NodeBridge`) over public `RecursivePool.submit` and `Evaluation.add_done_callback`; the duplicate `bridges`/`completions` maps are gone, and the executor waits on condition/version notifications instead of sleeps. Cancellation, returned-work timeout, process records, run-log order, and verdict remain flow-owned; `flow.resolve()` prerequisite closure is fixed. Priority: low completed as flow cleanup.
- [x] **Strengthen edge/internal tests before moving internals.** Added `test_arguments.py` argument-matrix coverage, `test_boundaries.py` AST import-direction/facade checks, pool busy/cancel/cycle/callback cleanup tests, and future stale-settlement/metadata/process/ordering/public-snapshot tests. Priority: high prerequisite for the restructures above.

### Recommended Sequence

1. Add targeted edge/internal tests for current behavior.
2. Atomic `StepState` + engine protocol; break the internal/public import cycle.
3. Extract the evaluation engine; unify `Evaluation.cancel()` and `_cancel_pending_locked()` around one explicit entry-state cleanup path; deliver callbacks outside the lock.
4. Public surface hardening (`outcome_for` removal, read-only inputs/dependencies) and reference/test updates.
5. Optional flow bridge extraction; leave flow/futures boundary intact.

### Batch Status (2026-12-18)

Steps 1-4 are complete; step 5 (flow bridge extraction) was completed in the Flow Bridge Cleanup section below. The new edge tests exposed and fixed two cleanup bugs during the batch: returned-work busy rejection leaked the triggering step claim, and plain-future dependency cycles were cancelled instead of surfacing `CycleError`.

Verification: `.venv/bin/python -m pytest -q --disable-warnings --maxfail=5` -> `642 passed, 3 warnings`; coverage run (workspace except GUI) -> `529 passed`, total coverage `92.99%` (target 90%); `.venv/bin/ruff check packages tests` -> `All checks passed!`; `git diff --check` clean; import-direction AST tests pass. Primary docs updated (`packages/futures/docs/reference.md`, `CHANGELOG.md`).

### Solution-Critique Follow-up (2026-12-18)

Accepted recommendations: repair the open contract failures, then re-partition the evaluation internals and align graph/docs evidence. Flow scheduler/run-log/verdict ownership stays unchanged; its private bridge cleanup is recorded below.

- [x] **Mixed returned/declared cycles fixed.** Added combined `WaitGraph` edges for declared dependencies and returned-work waits; a mixed cycle now raises `CycleError` before waiting instead of timing out (`_internal/wait_graph.py`, `_internal/resolution.py`).
- [x] **Deferred force implemented.** A `force=True` submission whose root is owned by another evaluation now waits race-safely for release and runs next, leaving the current run unaffected; non-force busy-step rejection is unchanged (`_internal/claims.py`, `_internal/evaluation.py`, `recursive_pool.py`).
- [x] **Evaluation core re-partitioned.** Scheduling/claims/locking stay in `_internal/evaluation.py`; unified resolution and origin policy moved to `_internal/resolution.py`; combined wait graph moved to `_internal/wait_graph.py`. Dispatch is injected by the pool, executor futures are observed, and unexpected worker exceptions surface to the evaluation.
- [x] **Graph view consistency.** `RecursiveGraph` shape/render/to_dict honor `dependencies=` for arbitrary nodes; `iter_postorder` is iterative (deep graph covered).
- [x] **Dead internal cleanup.** Removed unused `Outcome` mutators, `TimedRun` inspection properties, unused state wrapper, and duplicate `_function_name` helper.
- [x] **Contracts and release metadata aligned.** CP-092 now states invalidation/no-current-result semantics; `reference.md` documents deferred force and graph lookup; stale 02-architecture leaves and indexes now match the three public surfaces; `packages/futures/pyproject.toml` version is `5.0.0`.
- [x] **Regression/evidence tests expanded.** Futures tests now cover deferred/cancelled/repeated force, mixed cycles, arbitrary-node graph views, deep traversal, input invalidation/selective rerun, returned-work failure/origin/input resolution, observer lifecycle, retry timeout/delay edges, cross-evaluation cancellation, deterministic concurrency, and real failure-origin cancellation clearing.

Verification after follow-up: `.venv/bin/python -m pytest -q --disable-warnings --maxfail=5` -> `662 passed, 3 warnings`; coverage run (workspace except GUI) -> `549 passed`, total coverage `93.49%` (target 90%); `.venv/bin/ruff check packages tests` -> `All checks passed!`; `git diff --check` clean.

### Flow Bridge Cleanup (2026-12-18)

- [x] **Flow-private bridge/tracker.** Added `packages/flow/src/sequence_extensions/flow/_internal/execution/bridge.py` (`_CompletionTracker`, `_NodeBridge`): one completion future per node, idempotent submit, public `Evaluation.add_done_callback` mirroring, dispatch-failure settlement, cancellation/synthetic settlement, and race-safe version/condition notifications. Removed the duplicate `bridges`/`completions` maps and fallback completion lookup.
- [x] **Completion-driven executor.** Replaced `sleep(0.01)`/`sleep(0)` polling in `executor.py` with condition/version waits; cancellation watcher notifies the condition; dynamic submissions, missing-node discovery, owned-pool failure cancellation, caller-owned pool preservation, and final drain semantics preserved.
- [x] **Returned timeout and finalize cleanup.** Returned-work timeout observes the node bridge and no longer re-submits `pending`; `Finalize` uses the single completion accessor and consolidated returned-cause logic while preserving log order and record bytes.
- [x] **Resolve prerequisite closure.** `FlowExecutor.resolve()` now resolves needed argument dependencies before the target; explicit-node and auto-resolve frontier paths no longer hang on unresolved dependencies.
- [x] **Flow docs and tests updated.** Flow docs aligned to public futures API (`run()`, `failure_origin`, public `validate`/`Evaluation` callbacks) and bridge/condition internals; added flow tests for bridge/tracker semantics, dynamic submit during wait, cancellation wakeup, resolve closure, returned plain/gather timeouts, finalize causes, and process dispatch failure.

Verification after flow cleanup: `.venv/bin/python -m pytest -q --disable-warnings --maxfail=5` -> `679 passed, 3 warnings`; coverage run (workspace except GUI) -> `566 passed`, total coverage `93.74%` (target 90%); `.venv/bin/ruff check packages tests` -> `All checks passed!`; `git diff --check` clean.

### Cancellation Scope and Timing Verification (2026-12-22)

- The focused pre-change baseline passed 185 tests. Pristine HEAD with current tests gave six failures and one compatibility-control pass across seven focused cases. The initial futures cancellation tests gave 10 old-code failures. The reentrant process-pickling regression failed pre-fix under a watchdog, and same-graph finalization exclusion failed pre-fix for cancelled, ok, and error runs.
- Futures coverage maps start ordering, exact active/pending/returned-work cancellation, scope isolation, claim retention, process reaping, reentrant pickling, and pool shutdown to `packages/futures/tests/test_cancellation.py:70-453`. Flow coverage maps verdict ordering, root-result success, finalization exclusion, separate-graph concurrency, sequential rerun, and abandoned-work rejection to `packages/flow/tests/test_cancellation.py:26-639`, `packages/flow/tests/test_run.py:391-454`, and `packages/flow/tests/test_process_pool.py:224-267`.
- The full engine command `pytest tests packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests packages/umbrella/tests --cov --cov-report=term-missing` gave 673 passed and 93.90% coverage. Futures gave 145 passed, flow 318 passed, and GUI 144 passed with one existing StarletteDeprecationWarning. `ruff check packages tests` reported all checks passed; five repeated focused cancellation/process runs each gave 41 passed; `git diff --check` was clean.
- Verification was Linux only, so non-Linux process behavior is unverified. Abandoned arbitrary Python is not joined, and external or user-spawned work remains caller-owned. This change added no graceful drain or schema/public-surface expansion.

### Non-Goals

- Do not reopen public naming/surface design or reintroduce compatibility aliases.
- Do not split futures back into many tiny public modules; three surfaces are working.
- Do not merge flow run-log/verdict/process-policy semantics into futures.
- Do not rewrite thread/process attempt execution again; the unified attempt engine is working.
