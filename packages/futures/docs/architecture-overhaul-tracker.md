# Futures Architecture Overhaul — Work Tracker

Status: implementation complete; full workspace verification passed.
Updated: 2026-12-18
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
- [x] Re-evaluate only changed steps and dependents; unchanged work reused; stale results cannot overwrite.
- [x] Force a one-time full-chain rerun without changing inputs, limits, observers, or relationships.
- [x] Cancel pending work owned by one evaluation; running work continues; other evaluations unaffected.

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
- [x] Build a use-case-to-contract-test matrix covering CP-066, CP-068, CP-076, CP-088, CP-089, CP-090, CP-091, CP-092, CP-093, CP-094, CP-097, CP-098, CP-101, CP-102, CP-103, CP-104, CP-105.
- [x] Record current behavioral baseline for tests that survive the interface change.
- [x] Confirm `flow` migration order and umbrella impact.

### Phase 1 — Core and future surface

- [x] Implement step spec/input/revision/generation and raw outcome model.
- [x] Consolidate argument layout/dependency discovery/override/reset.
- [x] Implement the shared attempt engine and thread/process backends; retire duplicated retry loops and private Future manipulation.
- [x] Implement future surface operations, including direct input availability checks, clear-state, and stale-settlement guard.
- [x] Tests for CP-068, CP-089, CP-090, CP-091, CP-093, CP-094, CP-101; include pending/failed/cancelled input refusal.

### Phase 2 — Graph surface

- [x] Implement the single graph kernel and projections, including generic dependency lookup.
- [x] Move shape types/rendering/validation under graph; expose returned-edge metadata through a public read model.
- [x] Implement failure-origin metadata/query with current-outcome lifetime; cover cancelled intermediates and returned work.
- [x] Remove monkey-patching and duplicate walks.
- [x] Tests for CP-088, CP-098, CP-102, CP-103, CP-105.

### Phase 3 — Pool surface

- [x] Implement `RecursivePool` and per-evaluation state with isolated cancellation/result ownership.
- [x] Implement busy-step ownership and whole-evaluation rejection on conflict, with pending cancellation, running completion, settled results kept; direct runs unclaimed.
- [x] Implement bounded scheduling, dependency failure propagation, and evaluation cancellation.
- [x] Implement returned-work resolution and evaluation-time wait-cycle detection.
- [x] Implement reuse/comparison gate, selective rerun, clear-state invalidation, and one-time force.
- [x] Tests for CP-066, CP-076, CP-092, CP-097, CP-104, including busy-step rejection, concurrent-evaluation, and stale-settlement scenarios.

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
- [x] All 17 active futures use cases have tests tied to their `CP-xxx` ids.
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
