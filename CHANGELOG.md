# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- **Futures architecture overhaul (5.0.0).** Replaced the `GraphFuture` /
  `GraphPool` / `shape` / `mechanics` interface with three public surfaces:
  `RecursiveFuture` (`recursive_future.py`), `RecursiveGraph`
  (`recursive_graph.py`), and `RecursivePool` (`recursive_pool.py`), plus
  unprefixed helper types (`AttemptPolicy`, `Evaluation`, `GraphShape`, `Edge`,
  `FailureOrigin`, errors). No compatibility layer remains.
- **Explicit state ownership.** Steps own definitions/inputs/raw outcomes;
  evaluations own per-evaluation entries, claims, returned-work resolution, and
  cancellation. Nodes no longer hold pool state; one graph kernel and one
  attempt engine replace duplicated traversals and thread/process loops.
- **Behavior updates.** Direct `RecursiveFuture.run()` rejects pending, failed,
  or cancelled future inputs with `UnavailableInputError`; pool evaluations
  reject a whole evaluation when reaching a step owned by another pool
  evaluation (`BusyStepError`), cancel pending work, let running work finish,
  and keep settled results; input override/reset invalidates the stored outcome
  and failure origin (a read before the next run/evaluation raises
  `RuntimeError`), and `clear_state()` blocks stale settlement; failure origins
  use the graph surface and live only while the outcome is current; `force=True`
  reruns a full chain once per evaluation and defers to the next evaluation
  while its root is busy, leaving the current run unaffected;
  `RecursiveGraph.shape`/`render`/`to_dict` and `GraphShape.snapshot` honor
  `dependencies=` for arbitrary nodes.
- **Internal evaluation restructure.** Per-evaluation scheduling and resolution
  split into `_internal/evaluation.py`, `_internal/resolution.py`,
  `_internal/wait_graph.py`, and `_internal/claims.py` over atomic
  `_internal/state.py`; claims carry release waiters and stale-generation
  settlements are ignored. No public surface change.
- **Public `mechanics` removed.** Exception normalisation is private core/flow
  behaviour; container substitution lives privately in flow `gather`; unused
  `ErrorValue` is removed. Flow migrated to public futures surfaces only.
- **Public surface hardening.** Removed the unused `Evaluation.outcome_for()`
  method; `RecursiveFuture.arguments` and `.dependencies` are now read-only
  snapshots (mutating a returned copy does not affect the step).

### Fixed

- **Nested process pools from a process step.** A process-mode attempt child is
  non-daemonic, so a step body (for example a grid-sweep node) can spawn its own
  process pool instead of failing with `daemonic processes are not allowed to
  have children`.
- **Busy rejection and plain-future cycles.** Busy rejection reached through
  returned work releases the triggering step claim; a cycle in plain-future
  dependency chains surfaces `CycleError` instead of cancelling the dependent.


### Added

- **`GraphFuture.reset_arguments()`.** Restores the arguments the node was
  built with (wholesale), recomputing `dependencies`; the mirror of
  `override_arguments`. Valid before a pool claims the node; raises
  `AlreadyBoundError` afterwards.

### Changed

- **`ProcessFuture` dissolved into `GraphFuture`.** The child-process attempt
  engine is now private (`sequence_extensions.futures._internal.process`); the one front
  is `GraphFuture`. Nodes built with `process=True` keep the same behaviour —
  one `spawn` child per attempt, per-attempt timeout that kills the child,
  retries with `retry_delay`, `on_attempt` reporting, and cancel/kill. The
  exactly-once attempt report bookkeeping is shared by the thread and process
  engines in `sequence_extensions.futures._internal.attempt`.
- **`AttemptPolicy` is public.** A frozen value object bundling a node's
  attempt options: `AttemptPolicy(timeout=None, retries=0, retry_delay=0.0,
  on_attempt=None)`, passed as `GraphFuture(fn, ..., policy=AttemptPolicy(...))`.
  The flat attempt keywords are sugar for it. Exported from the
  `sequence_extensions.futures` package root and the
  `sequence_extensions` umbrella root.
- **The futures facade shrinks to six names.** `is_dependency`,
  `iter_postorder`, and `dependency_graph` are static methods on
  `GraphFuture` only — the module-level twins are gone.
  `normalise_exception` and `settle_exception` moved from the facade to the
  `mechanics` module path, which re-exports the settlement rule. The whole
  facade is now `AlreadyBoundError`, `AttemptPolicy`, `CycleError`,
  `GraphFuture`, `GraphPool`, `UnboundNodeError`; importers of the five
  removed names switch to `GraphFuture.<name>` or
  `sequence_extensions.futures.mechanics`.
- **`futures` internals split into single-purpose `_internal` modules.**
  `node.py` keeps `GraphFuture` and `pool.py` keeps `GraphPool`; the rest is
  distributed: `thread_attempt` (thread engine), `process` + `child` (child
  process engine), `binding` (graph wiring), `chaining` (result forwarding),
  `lifecycle` (hooks), `arguments`, `attempt`, `settlement`, `timeout`,
  `errors_as_values`, `containers`, `fanout`, `traversal`, `errors`.
  `mechanics.py` is now the thin public module path over the mechanics
  `_internal` modules. Public surface unchanged.
- **Module-level free functions grouped onto owner and namespace classes.**
  Across `futures`, `flow`, and `flow_runner`, helpers are `@staticmethod`s
  on their owner (`GraphFuture`, `AttemptPolicy`, `GraphPool`, `GraphShape`,
  `TimedRun`, `ErrorValue`, `ProcessAttempt`, `Unset`, `Slot`, `NodeFunction`,
  `ChildResult`, `FlowExecutor`, `RunLog`, `HeadlessRun`) or on a stateless
  class naming the concern (`Arguments`, `PoolBinding`, `Chaining`,
  `Lifecycle`, `Settlement`, `Traversal`, `Containers`, `Fanout`,
  `ChildProcess`, `Context`, `OptionChecks`, `AttemptExecution`,
  `AttemptRecords`, `Gather`, `NodePickling`, `ProcessChild`, `Direct`,
  `Finalize`, `Cancellation`, `GraphNodes`, `Params`, `PlanBinding`,
  `PlanDocument`, `PlanSchema`, `AttemptRecording`, `Records`, `Serialize`,
  `Discovery`, `ModuleLoader`, `FlowSelection`, `PlanRunner`, `CLI`).
  `_internal.policy_resolution` is folded into `AttemptPolicy.resolve`.
  Public module-level names, `__all__` lists, documented module paths, and
  pickle/monkeypatch anchors are unchanged.
- **`node`, `policy`, and `pool` are module paths at the package root.**
  `GraphFuture`, `AttemptPolicy`, and `GraphPool` moved out of `_internal` to
  `sequence_extensions.futures.node`, `.policy`, and `.pool`, each exporting
  its one object; the package root re-exports the same six names.
- **Private tier consolidated into one `_internal` subpackage per engine,
  plain names inside it.** `sequence_extensions.futures._internal` (after
  `node`, `policy`, and `pool` moved to the package root: attempt, process,
  settlement, traversal, errors),
  `sequence_extensions.flow._internal` (executor, graph, params, version,
  config/, execution/, planning/, recording/), and
  `sequence_extensions.flow_runner._internal` (discovery) hold everything that
  was a leading-underscore module or subpackage; the underscore stays only on
  the `_internal` subpackage itself. Function, class, and constant names
  inside `_internal` lost theirs, including the five subclass hooks
  (`schedule_node`, `ensure_executor`, `submit_to_executor`,
  `resolve_arguments`, `settle_exception` on `GraphPool`/`GraphFuture`),
  `flow`'s `Pass`, `ChildResult`/`ChildFailure`, `ParamSpec`,
  `build_param_specs`/`build_root_specs`/`param_entry`,
  `signature_param_specs`/`has_var_keyword`, and the plan-document constants.
  Instance attributes keep their leading underscore.

### Removed

- **`ProcessFuture` and its `process_future` module path.** Use
  `GraphFuture(fn, ..., process=True)` instead.
- **The `graph_future` module path.** The package root is the facade; the
  module paths are `node`, `policy`, `pool`, `mechanics`, and `shape`.
- **`packages/futures/examples/process_future.py`.** The child-process demo
  now lives in `examples/attempts.py` (`process_retry`).

## [4.0.0] - 2026-12-15

### Added

- **`GraphFuture` attempt options and cancellation.** Reserved keyword-only
  options `process`, `timeout`, `retries`, `retry_delay`, and `on_attempt` add
  process-backed nodes (through `ProcessFuture`), per-attempt thread timeouts
  and retries, and per-attempt reporting with status `ok`/`error`/`timeout`/
  `cancelled`; defaults keep the direct call path unchanged. `GraphFuture.cancel()`
  cancels a pending node before dispatch, kills a running process child, or
  cancels a running thread node immediately with late results discarded and
  retry waits woken; dependents cancel through the existing cascade.
- **`on_attempt` on `ProcessFuture`.** The same per-attempt callback signature
  is accepted directly, invoked once per attempt on the observing thread with
  callback exceptions swallowed.
- **`errors_as_values` and `ErrorValue`.** The mechanics module gains a wrapper
  that converts a raised `Exception` into a returned `on_error(exc)` value or
  a frozen picklable `ErrorValue(type, message)` while a non-`Exception`
  `BaseException` still propagates; both are exported from `mechanics.__all__`
  only, leaving the facade at eleven names.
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
  default.
- **`GraphFuture` guard hook.** Reserved keyword-only `guard` accepts a
  callable invoked before a not-yet-done `result()` blocks; flow uses it for
  its in-body deadlock guard without a future subclass. The hook is generic
  and has no flow dependency.
- **Flow graph/executor split (`IMP-040`).** `FlowGraph` and `FlowNode` carry
  the mutable graph, `FlowExecutor` carries construct/resolve/set_auto_resolve/
  override/reset/export/run, and the public `sequence_extensions.flow` surface
  is exactly seven names: `@node`, `gather`, `FlowGraph`, `FlowNode`,
  `FlowExecutor`, `Run`, `RunLog`. Inspection resolves declared
  `auto_resolve` nodes to provisional values without writing a run log;
  `run` clears provisional values and executes everything on `GraphFuture`
  directly (policy retries/timeouts/process children/cancellation and the
  guard hook). Cooperative `run(cancel=threading.Event)` returns a complete
  `Run` with `status="cancelled"` without raising.
- **`flow-plan/3` wire contract.** Export is a graph document with root input
  values, per-node parameters/policy/`auto_resolve`, and edges, with no
  executor setting; node parameter `value` fields are optional (omitted by the
  default inspection export, kept by `values=True`). The published JSON Schema
  is `sequence_extensions/schemas/flow-plan-3.schema.json`; `construct(...,
  plan=...)` validates it strictly and rejects unknown inputs, nodes, or
  settings before execution.

### Changed

- **Flow runtime simplified around the IMP-040 interface.** The flow
  executor is split into private modules for parameter specs, plan binding,
  execution pass, finalization, direct calls, and attempt-record assembly; dead
  attempt-runner leftovers are removed, the thread/process attempt callbacks
  and finalize paths are unified, and flow uses `GraphFuture` policy and
  `futures.mechanics.collect` directly. Public names, signatures, and run-log
  output are unchanged; a process-mode retry that eventually succeeds no
  longer leaves a stale node error, and a timed-out plain call inside a run now
  records an end timestamp.
- **Flow nodes run on `GraphFuture` options and `ProcessFuture`.** Retry,
  timeout, isolation, cancellation, and the deadlock guard are node-future
  options (`process`, `timeout`, `retries`, `retry_delay`, `on_attempt`,
  `guard`, `cancel()`), so the library owns the attempt loop and child kill
  while flow's callbacks write attempt records and map the verdict. A timed-out
  process attempt kills the child and the parent writes the `timeout` record so
  the log is complete when the run returns. Node aliases are per module so a
  `spawn` child regenerates them: module-level nodes pickle, while a node
  defined inside a function is a dispatch failure; a process-mode script needs
  an `if __name__ == "__main__":` guard.
- **Runner and GUI on the seven-name flow interface.** The headless API
  (`run_flow`, `load_flow_module`, `select_flow`, `require_plan_document`,
  `HeadlessRun`) and `flow-runner` CLI now build and run via `FlowExecutor`,
  `FlowGraph`, `Run`, and `RunLog`; `run_flow` takes `executor_options`; plans
  are `flow-plan/3` with no executor settings, and overrides go through
  `FlowExecutor.override` or `construct(..., plan=...)`. The GUI validates and
  derives parameter/policy form metadata from the published
  `flow-plan-3.schema.json` artifact, serves `/api/schema`, routes edits
  through the plan document and `FlowExecutor.override`, and drops the
  run-options UI.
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
  swallows the cancellation race; flow uses it for cancellation and bind races.
  `normalise_exception` and `settle_exception` stay public on purpose: together
  they encode the rule that a `BaseException` never crosses a future boundary.

### Removed

- **Old flow public surface and internals.** `execute_flow`, `plan_document`,
  `apply_override`, `execute_plan`, `diff_plans`, `plan_manifest`, `RunOptions`,
  `NodePolicy`, `NodeIdentity`, `FlowFuture`, `FlowOutcome`, `ProcessGraphPool`,
  `ProcessDispatchError`, `NodeTimeoutError`, `plan_schema`/`jsonable` public
  exports, the `flow-plan/2` schema file, run-level retries/timeouts and node
  defaults, and `RunLog.diff`/plan-run comparison members are removed; plan and
  run comparison are external on plain JSON. Flow-private attempt loops,
  process pool wrappers, and `_internal/planning/dag.py` are deleted in favor of
  `GraphFuture`/`GraphPool` and flow's graph/executor.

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

