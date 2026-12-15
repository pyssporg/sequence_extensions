# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **`ProcessFuture`.** `sequence_extensions.futures.process_future` runs one
  callable in a fresh `spawn` child and exposes it as a real
  `concurrent.futures.Future`: a per-attempt `timeout` that kills the child,
  `retries` with `retry_delay`, and `cancel()` and `kill()` that stop work
  already started. One child per attempt is what makes the guards real — a thread
  cannot be preempted and a `ProcessPoolExecutor` worker cannot be killed
  alone. No flow dependency: its only package import is the settlement rule it
  shares with the graph worker.
- **`mechanics` module.** `sequence_extensions.futures.mechanics` carries the
  generic future mechanics with no policy, run log, or run identity:
  `run_with_timeout` and its `TimedRun` verdict, `chain`, `cancel_pending`,
  `collect`, and `wait_all`. It reuses `settle_exception` instead of
  re-implementing it, is module-level only, and is not part of the facade's
  eleven names.
- **`GraphPool.close()`.** Idempotent, terminal shutdown for callers that do
  not use the pool as a context manager.
- **Claim-only `GraphPool.bind`.** `bind(gf, dispatch=False)` claims and wires
  the reachable nodes and records them on the pool, still validating the cycle,
  but creates no executor and schedules nothing; `bind(gf)` keeps submitting by
  default. The flow plan pass now uses it instead of a dispatch-disabled pool
  subclass.

### Changed

- **Flow calls the futures mechanics.** The flow engine no longer keeps private
  copies of generic future mechanics: the node attempt deadline and the
  whole-run root deadline use `run_with_timeout`/`TimedRun`, the attempt loop's
  inline inner-future cancel uses `cancel_pending`, its race-swallowed
  settlement uses `settle_result` and `settle_exception`, and `drain` uses
  `wait_all`. Flow-only behaviour — verdicts, policy, run log, the timer race,
  process records — stays in flow.
- **Futures implementation split.** The futures package now keeps its
  implementation in private modules behind the `graph_future` facade; public
  names are unchanged, and the distribution and import root were renamed from
  `graph` to `futures`.
- **Declared edges freeze on bind.** `GraphFuture.function`, `arguments`, and
  `dependencies` are read-only once a pool claims the node.
- **Dispatch hooks documented.** The five subclass hooks are now recorded as a
  supported contract rather than "not public API".
- **Futures surface gains the common call aliases.** `GraphFuture` carries
  `is_dependency`, `iter_postorder`, and `dependency_graph` as `staticmethod`
  aliases, so a caller who imports only `GraphFuture` and `GraphPool` reaches
  them; the module-level functions stay canonical.
- **Settlement gains `GraphFuture._settle(exc)`.** The protected hook delegates
  to the module-level `settle_exception`, settles a future at most once, and
  swallows the cancellation race; `ProcessGraphPool` calls it as
  `node._settle(exc)`. `normalise_exception` and `settle_exception` stay public
  on purpose: together they encode the rule that a `BaseException` never crosses
  a future boundary, and the flow attempt loop needs that rule without
  re-implementing it.
- **Plan pass uses a claim-only bind.** `_PlanPool` is gone; `plan_document`
  binds a plain `GraphPool(max_workers=None)` claim-only, so the DAG is recorded
  with no executor and nothing runs.
- **Settle path cleanups.** The run's settle phase closes the pool with `close()`
  instead of `pool.__exit__`; node settlement stays on the `_settle` hook.

### Fixed

- **Cross-pool bind is atomic.** Two pools racing on one node now produce
  exactly one owner and one `AlreadyBoundError`; before, both could bind it,
  letting one pool's exit cancel the other's work.
- **Graph contract tests.** Pin the settlement race, the `visiting=` walk
  argument, a chained plain `Future`, a reachable foreign dependency, and the
  concurrent cross-pool claim.

## [3.2.0] - 2026-11-24

### Added

- **Headless one-shot run API.** `sequence_extensions.flow_runner.headless`
  exposes `run_flow` plus `load_flow_module`, `select_flow`,
  `require_plan_document`, and `HeadlessRun`, re-exported from
  `sequence_extensions.flow_runner`. Both frontends are thin adapters over this
  single unit: it loads the module, selects the flow, gates the plan against
  `flow-plan/2`, and runs it, so the CLI and the GUI no longer re-derive module
  loading, flow selection, or run projection.

- **Local offline GUI.** A `seq_ext_gui` package and a `seq-ext-gui` console
  script provide a local web UI for previewing and running flow plans. The GUI
  is available through the optional `gui` extra; the engine remains a plain
  dependency with no GUI packages required.

### Fixed

- **Caller-owned pools drain when the root node fails.** Every failed run set
  the cancellation flag, which is the engine-owned pool's settle signal; a node
  still queued on a caller-owned pool could be aborted before its body ran. The
  flag is now set only for engine-owned pools and run-level timeouts, so
  caller-owned work is drained as documented and the run log stays complete.

## [3.1.0] - 2026-11-13

### Added

- **`flow-plan/2` JSON Schema.** `sequence_extensions.flow.plan_schema()`
  returns a JSON Schema (draft 2020-12) for the strict, fully-emitted plan
  document, and the same schema ships as
  `sequence_extensions/schemas/flow-plan-2.schema.json` in the wheel, sdist,
  and GitHub release. Host applications can validate plans against the
  published contract instead of hand-mirroring the document shape. The
  checked-in artifact is guarded by a drift test asserting it equals
  `plan_schema()`, and `execute_plan` still accepts looser input without a
  `value` per parameter.

- **Identity-addressed node overrides.** `NodeIdentity(name, path, instance)`
  identifies one submitted occurrence: `instance` counts submissions sharing
  `(name, path)` in submission order, so it survives a body that returns
  futures out of order. `RunOptions.parameters` / `node_policies` accept a
  name (legacy, every occurrence) or an identity (exact, wins over name).
  `apply_override` node entries accept `path` + `instance` to target one
  occurrence; both together or neither, and an unknown identity is an error.

### Changed

- **Plan document paths include the run root.** `nodes[].path` now mirrors a
  real run (`["campaign", "simulate"]`), not the plan-time bare name. The
  plan pass runs the root body with the root on the path, so document and
  runtime identities match for `execute_plan`.

## [3.0.1] - 2026-11-10

### Changed

- **Ruff pinned to 0.16.x.** The whole tree is formatted with `ruff format`
  (0.16.10); pre-commit and the CI format check now share one formatter.
- **CI hardening.** `tests.yml` and `wheels.yml` are stricter: timeout,
  wheel/sdist build and smoke-test, and a checkout-left-clean check.

