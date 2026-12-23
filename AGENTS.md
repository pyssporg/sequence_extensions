# AGENTS

## Vision first (required)

Before you read code, edit files, or plan a change, read the project vision:

**`packages/umbrella/docs/breakdown/00-intent/vision.md`**

It states why this repository exists, what it commits to, and what it refuses to
become. It is the first document to read, not a reference of last resort.

- Read it in full before making any change to code, tests, docs, or artifacts.
- Judge every proposed change against it. If a change conflicts with the vision,
  its commitments, goals, or non-goals, stop and surface the conflict; do not
  implement it silently.
- If the work shows the long-term direction is wrong, change the vision
  deliberately first, then the code. Never let the repository drift away from
  its stated intent.

## Rules

1. **Don't assume. Surface tradeoffs.** If a contract is ambiguous, stop and say
   so rather than picking a behaviour silently.
2. **Minimum code that solves the problem.** Nothing speculative.
3. **Touch only what you must.** Clean up only your own mess.
4. **Define success criteria and verify.**

## Repository Focus

`sequence_extensions` provides higher-order helpers for Python sequences plus a
futures library and a mini flow engine on it: bounded parallel campaigns,
deterministic policy, and a JSON-lines run log, local or at HPC.

The repository is a six-distribution workspace under `packages/`, listed here in
dependency order:

- `packages/ext` -> `sequence_extensions.ext` (dist `sequence-extensions-ext`)
  holds the list, dict, and generator helpers.
- `packages/futures` -> `sequence_extensions.futures` (dist
  `sequence-extensions-futures`) holds the futures library: the `RecursiveFuture` step surface,
  the read-only `RecursiveGraph` surface, the `RecursivePool` evaluation
  surface, and the graph substrate — scheduling, dependency and returned-work
  resolution, policy override, and downstream invalidation.
- `packages/flow` -> `sequence_extensions.flow` + `sequence_extensions.schemas`
  (dist `sequence-extensions-engine`) holds the six-name flow surface
  (`@node`, `gather`, `FlowGraph`, `FlowExecutor`, `Run`, `RunLog`), the run
  layer over the futures graph (audit, policy precedence, plan, log, identity,
  process envelope, occurrence metadata), process-backed execution, and the
  published `flow-plan/4` JSON Schema.
- `packages/runner` -> `sequence_extensions.flow_runner` (dist
  `sequence-extensions-runner`, script `flow-runner`) holds the public headless
  run API (`headless.py`) and the CLI over it.
- `packages/gui` -> `seq_ext_gui` (dist `sequence-extensions-gui`, script
  `seq-ext-gui`) holds the optional web GUI.
- `packages/umbrella` -> the `sequence_extensions` root facade (dist
  `sequence-extensions-flow`): it depends on the four engine distributions and
  carries the `dev` and `gui` extras.
- Dependencies follow that order, from a higher layer down to a lower one: a
  package may import and declare only packages that come before it. The lower
  layer is the parent and must never be aware of a higher-layer child — no
  parent imports it, mentions it in a dependency, reaches into it at runtime,
  or names it in its own docs. The table, edges, and boundary rules live in
  `docs/architecture.md`.
- The run log is the executed truth of a run; re-running is a fresh run.

Tests live beside the packages
(`packages/{ext,futures,flow,runner,gui,umbrella}/tests`); the flow package owns
the e2e golden and its fixture guard. Root `tests/` keeps only the workspace
marker policy; the examples themselves live beside their packages. Root
`pyproject.toml` is workspace tooling only (pytest/ruff/coverage), not a
distribution.

### GUI

- `packages/gui/src/seq_ext_gui/` holds the optional local web GUI: a FastAPI
  app, a one-shot subprocess worker, and a vanilla-JS front end that displays
  and runs current `flow-plan/4` override-and-exploration documents. It ships as its own distribution
  (`sequence-extensions-gui`), pulled in by the umbrella's `gui` extra
  (`sequence-extensions-flow[gui]`); its tests live in `packages/gui/tests/`
  and its sample project in `packages/gui/examples/imaginary_flow/`.
- The dependency is one-way: the GUI imports the engine, the engine never
  imports `seq_ext_gui`. Engine changes are their own work, not a GUI feature.
- **Engine API only.** Call the headless run API — `run_flow`, `resolve_flow`,
  `load_flow_module`, `select_flow`, `require_plan_document`, `HeadlessRun`,
  `HeadlessInspection` — plus `find_nodes` from `sequence_extensions.flow_runner`,
  and the flow public
  surface as exported by `sequence_extensions.flow`: `node`, `gather`,
  `FlowGraph`, `FlowExecutor`, `Run`, and `RunLog`. Never copy
  engine logic into the GUI. The `flow-plan/4` override-and-exploration shape
  belongs to the engine: its real root selects the flow, root inputs and
  exact-identity overrides are authoritative, explored returned relationships
  record inspection, and cached nodes, edges, and effective metadata are display
  data only. Validate only current v4 against the engine-published schema
  (`schema.py` loads `sequence_extensions/schemas/flow-plan-4.schema.json`);
  older markers fail as unsupported. Never re-declare the document model locally.
- **Isolation.** Every evaluate, discover, resolve, or execute runs in a fresh
  subprocess. The web process never imports user flow modules.
- **Code wins.** Values a flow binds explicitly cannot be overridden. Mark such
  parameters read-only in the UI; do not pretend an edit took effect.
- **Per-node policy goes through the plan.** Edits live in
  `state.plan.overrides` and reach the engine through the plan document
  (`FlowExecutor.override` or `construct(..., plan=...)`), keyed by exact node
  identity (name, path, instance) so each edit targets one occurrence; there is
  no name-wide form. Cached `state.plan.nodes[].policy` is display data only.
  Current code synchronizes before operational use and decides code-wins. Never
  mutate `NodeFunction` attributes.
- **Offline UI.** No CDN links, no network assets, no build step.
- **Boring code.** Standard library first, minimal dependencies, no speculative
  abstractions.

## Hard constraints

- **Zero runtime dependencies.** Python >= 3.11 and the standard library only.
- **The run log is the product.** It must be complete the moment a flow
  returns, and diffable, greppable, and readable without the code beside it.
- **Deterministic by default.** Same code and inputs give the same verdict; the
  same run log compares equal.
- **No scheduler integration.** HPC is reached through recipes (a task that
  sbatches and polls), never adapters.
- **Payloads belong to the caller.** A node payload is data the caller already
  owns; the engine does not reach into another project's internals.
- **Standard artifacts first at library borders.** If no standard covers the
  need, only a documented public API type may cross; internal modules, private
  objects, and adapter-only structures never do.
- **One node primitive.** `@node` wraps plain functions with policy; futures
  passed as arguments are dependency edges. Do not add a second execution model.

## Code guidelines

- Campaigns are ordinary Python: functions, loops, decorators. Do not introduce
  a representation the user has to learn.
- Keep the engine small; prefer a clear standard-library implementation over a
  dependency or an abstraction layer.
- Preserve the log schema as a contract; changes to it need a deliberate
  migration, not an incidental edit.

## Conventions

- Current state lives in the package breakdowns under `packages/*/docs/breakdown/`
  plus the product-wide umbrella store at `packages/umbrella/docs/breakdown/`,
  in the eight layers (review is the eighth).
- Dated history lives in `packages/umbrella/docs/archive/archive.zip`; read it
  record-by-record and never treat it as current state.
- Candidate changes live in `packages/umbrella/docs/breakdown/06-evolution/selected/`; the
  roadmap is `packages/umbrella/docs/breakdown/06-evolution/roadmap.md`.
- Current-state leaves are present tense. One fact has exactly one home.
- Generated registers in `packages/umbrella/docs/archive/` are not hand-edited.

## Environment

- Bootstrap with `./setup.sh`, which creates `.venv` at the repo root and
  installs all six packages editable plus the dev tools. Manually:
  `pip install -e packages/ext -e packages/futures -e packages/flow -e packages/runner -e packages/gui -e packages/umbrella`,
  then `pytest`, `pytest-cov`, `ruff`, `jsonschema`, and `httpx`. The base
  install (`pip install sequence-extensions-flow`) stays zero-dependency; GUI
  dependencies arrive only through the `gui` extra.
- Run tests with `pytest` (the root config sets `pythonpath` and `testpaths`,
  so bare `pytest` runs the workspace suite). The coverage target is 90 percent
  for the engine:
  `pytest tests packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests packages/umbrella/tests --cov`;
  the GUI suite is `pytest packages/gui/tests`.
- Lint with `ruff check packages tests` (one root config, line length
  100, target py311).
