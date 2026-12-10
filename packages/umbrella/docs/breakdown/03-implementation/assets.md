---
id: INFO-005
type: info
title: Implementation asset map
summary: File-by-file map of the six-package workspace, its key config, and its entry points
date: 2026-11-13
status: current
---

# Implementation asset map

The workspace is six distributions under `packages/`, each with its own `pyproject.toml`, source tree, docs, and tests beside it; runnable examples sit beside `ext`, `graph`, `flow`, `runner`, and `gui`. The five engine and runner packages share the `sequence_extensions` namespace; the GUI is `seq_ext_gui`. Python >= 3.11, MIT; the engine distributions have zero runtime dependencies, and the GUI's third-party dependencies arrive only through the umbrella's `gui` extra. About 4,000 source lines. Component design lives in `INFO-003`; the flow engine design in `INFO-011`.

## Layout

- `pyproject.toml` — workspace tooling only: pytest `pythonpath`/`testpaths`, coverage source, markers, and the one ruff config. It declares no distribution.
- `packages/ext/pyproject.toml` — `sequence-extensions-ext`, its own version, owning `packages/ext/src/sequence_extensions/ext/` and `packages/ext/tests/`.
- `packages/graph/pyproject.toml` — `sequence-extensions-graph`, its own version, owning `packages/graph/src/sequence_extensions/graph/` and `packages/graph/tests/`.
- `packages/flow/pyproject.toml` — `sequence-extensions-engine`, its own version, owning `packages/flow/src/sequence_extensions/flow/`, `packages/flow/src/sequence_extensions/schemas/`, and `packages/flow/tests/`.
- `packages/runner/pyproject.toml` — `sequence-extensions-runner`, its own version and the `flow-runner` script, owning `packages/runner/src/sequence_extensions/flow_runner/` and `packages/runner/tests/`.
- `packages/gui/pyproject.toml` — `sequence-extensions-gui`, its own version and the `seq-ext-gui` script, owning `packages/gui/src/seq_ext_gui/`, its static assets, and `packages/gui/tests/`.
- `packages/umbrella/pyproject.toml` — `sequence-extensions-flow`, its own version, owning the root facade, the four engine dependencies, and the `gui` extra.
- `packages/*/examples/` — the runnable tours, each beside the package that owns it (`ext`, `graph`, `flow`, `runner`, `gui`)
- `packages/umbrella/src/sequence_extensions/__init__.py` — defines `__version__` and re-exports `ext` and `graph` from the package root
- `packages/ext/src/sequence_extensions/ext/list_ext.py` — `list_ext(list)`: map, filter, reduce, window, conversions, predicates
- `packages/ext/src/sequence_extensions/ext/dict_ext.py` — `dict_ext(dict)` and `KeyValueTuple` over (key, value) pairs
- `packages/ext/src/sequence_extensions/ext/gen_ext.py` — `gen_ext` static helpers: `to_list`, `recursive_gen`
- `packages/graph/src/sequence_extensions/graph/graph_future.py` — `GraphFuture` DAG node and `GraphPool` (bounded thread pool, event-driven, per-pool bind lock); accepts graph and plain futures (`DR-018`); `is_dependency`, `iter_postorder`, `GraphFuture.set_exception_if_pending`, `_submit_node` pool-extension seam
- `packages/flow/src/sequence_extensions/flow/__init__.py` — public surface of the flow layer
- `packages/flow/src/sequence_extensions/flow/_config/options.py` — `RunOptions` (including `node_policies`), `NodePolicy`, `UNSET`, `bind_flow_inputs`, `fill_parameters`, `_signature_parameters`
- `packages/flow/src/sequence_extensions/flow/_config/context.py` — `RunContext`, one ContextVar holding node path/attempt/worker state, attempt tokens
- `packages/flow/src/sequence_extensions/flow/_planning/dag.py` — DAG plan pass internals: `_PlanPool`, scope guards, node lookup, argument-name map
- `packages/flow/src/sequence_extensions/flow/_planning/document.py` — `flow-plan/2` document interface: `plan_document`, `plan_manifest`, `apply_override`, `execute_plan`
- `packages/flow/src/sequence_extensions/flow/_planning/schema.py` — `plan_schema()`: the draft 2020-12 schema built from plain Python data
- `packages/flow/src/sequence_extensions/schemas/flow-plan-2.schema.json` — the checked-in normative plan schema; packaged in the wheel and sdist
- `packages/flow/src/sequence_extensions/flow/_execution/node.py` — `@node`, `NodeFunction` (policy resolution, `submit()`)
- `packages/flow/src/sequence_extensions/flow/_execution/attempt.py` — `_AttemptRunner` (iterative retry/backoff/timeout loop, settlement, attempt logging, future fan-out)
- `packages/flow/src/sequence_extensions/flow/_execution/futures.py` — `FlowOutcome`, `FlowFuture`, `NodeTimeoutError` (deferred results, blocking guard)
- `packages/flow/src/sequence_extensions/flow/_execution/gather.py` — `gather` template planning/filling, cycle/depth guards, mapping and tuple-subclass shapes
- `packages/flow/src/sequence_extensions/flow/_execution/pickle.py` — node-function pickle transport (`__reduce__`/rebuild), process-pool alias
- `packages/flow/src/sequence_extensions/flow/_execution/process_pool.py` — `ProcessGraphPool` (process executor, parent-side record replay), `ProcessDispatchError`
- `packages/flow/src/sequence_extensions/flow/_execution/settle.py` — drain, owned-pool settle, worker-record replay, skip records
- `packages/flow/src/sequence_extensions/flow/_execution/run.py` — `execute_flow`, `Run`, `_RunAttempt` (top-level run identity, pool ownership, settle delegation, retries/timeout)
- `packages/flow/src/sequence_extensions/flow/_execution/_timeout.py` — `_run_with_timeout` shared timeout-thread helper
- `packages/flow/src/sequence_extensions/flow/_recording/runlog.py` — `RunLog` writer/reader (schema 2), reading toolkit, `fixed_clock` reference mode, `abandon` for late records
- `packages/flow/src/sequence_extensions/flow/_recording/records.py` — run-log record construction (node/run/skip, error field, jsonable arguments), UTC clock, safe node names, run-id shape
- `packages/flow/src/sequence_extensions/flow/_recording/serialize.py` — `jsonable`, strict JSON bytes, deterministic sets/nested keys, fixed clock constants
- `packages/flow/src/sequence_extensions/flow/_recording/diff.py` — diff identity, occurrence multiset, record comparison
- `packages/runner/src/sequence_extensions/flow_runner/headless.py` — public headless run API: `HeadlessRun`, `load_flow_module`, `select_flow`, `require_plan_document`, `run_flow`
- `packages/runner/src/sequence_extensions/flow_runner/__init__.py` — the `flow-runner` CLI over `headless.run_flow`: plan JSON loading, `--flow`/`--log` flags, exit codes
- `packages/runner/src/sequence_extensions/flow_runner/_discovery.py` — node discovery via `find_nodes` (listing is internal)
- `packages/runner/src/sequence_extensions/flow_runner/__main__.py` — `python -m sequence_extensions.flow_runner` entry

## Entry points

- CLI: `flow-runner PLAN.json --module MODULE [--flow NAME] [--log DIR]` (console script), `python -m sequence_extensions.flow_runner`, and the GUI's `seq-ext-gui`
- Public surface: root re-exports (`ext`, `graph`) plus `from sequence_extensions.flow import node, execute_flow, gather, Run, RunOptions, NodePolicy, FlowFuture, FlowOutcome, RunLog, plan_document, apply_override, execute_plan, plan_manifest, plan_schema`
- Run input: a root `@node` plus `RunOptions`; a `flow-plan/2` JSON document supplies inputs, node parameters/policy, and options, with the module and root selected on the command line (`CP-026`)
- Run output: `Run.result` plus `runs/<run_id>.jsonl` (default directory)
- Key config: the root `pyproject.toml` holds workspace pytest/coverage/ruff config; each `packages/*/pyproject.toml` holds its own build metadata and version; run-time config: one `flow-plan/2` JSON document per runner invocation
