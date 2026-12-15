# Runner — headless run API and `flow-runner` CLI

## Purpose

The integrator or pipeline owner uses this map to find the runner's scope, public API, verification, and operating entry points; without it, the boundary against the engine is unclear.

## Intent

Why the package exists as the core run API beside its adapters, and what it refuses to become, is owned by [Why the runner exists](00-intent/why-the-runner-exists.md) `INFO-057`; the layer order stays outside this package breakdown.

---

## Package contract

The runner drives a `flow-plan/3` run from outside the flow code. It owns the
host-side steps around the engine: load the module, select the root node, gate
the plan document, execute, and project the result. It depends on
`sequence-extensions-engine`; the one-way layer order is
[Architecture](/docs/architecture.md).

### Public interface

The package is `sequence_extensions.flow_runner`; the reusable API is
`sequence_extensions.flow_runner.headless`.

- `HeadlessRun` carries the selected flow, plan, and run.
- `load_flow_module` imports a module and finds its `@node` functions.
- `select_flow` resolves the root node from a name or the module's only node.
- `require_plan_document` checks a `flow-plan/3` document before execution.
- `run_flow` runs one flow and returns a `HeadlessRun`.
- `find_nodes` lists a module's nodes.
- `main` is the CLI entry point behind the `flow-runner` script.

Exit codes are `0` success, `1` run failure, and `2` usage or configuration
error. The API is documented in [the runner reference](/packages/runner/docs/reference.md); the recipe
walkthrough is [`hpc-recipes.md`](/packages/runner/docs/hpc-recipes.md).

### Architecture

The runner is a thin adapter over `sequence_extensions.flow` (`FlowExecutor`, `FlowGraph`, `Run`, `RunLog`). The CLI parses
arguments, reads the plan, words the output, and maps exit codes, then calls
the headless API. No engine logic is copied here: the plan
schema, execution, node policy, and run log stay in the engine.

### Implementation

Source: [`packages/runner/src/sequence_extensions/flow_runner/`](/packages/runner/src/sequence_extensions/flow_runner/).
The distribution is `sequence-extensions-runner`, declared in
[`packages/runner/pyproject.toml`](/packages/runner/pyproject.toml), and it
installs the `flow-runner` script.

- `headless.py` is the reusable API: `HeadlessRun`, `load_flow_module`, `select_flow`, `require_plan_document`, and `run_flow`.
- `__init__.py` is the `flow-runner` CLI over `headless.run_flow`: plan JSON loading, the `--flow`/`--log` flags, and exit-code mapping.
- `_discovery.py` finds a module's nodes through the `__node__` marker; the listing is internal to `find_nodes`.
- `__main__.py` is the `python -m sequence_extensions.flow_runner` entry.

### Verification

Tests live in [`packages/runner/tests/`](/packages/runner/tests/):
`test_headless.py` covers the API and `test_runner.py` the CLI. Run
`pytest packages/runner/tests`; the suite level is `level_component`.

### Operation

Install through the umbrella `sequence-extensions-flow`, which depends on this
distribution, or directly with `pip install sequence-extensions-runner`.

```bash
flow-runner plan.json --module mypackage.flows --flow campaign
flow-runner --module mypackage.flows --list
```

Local and HPC operating shape is [Running flows — local and at HPC](/packages/runner/docs/breakdown/05-operation/running-flows-local-and-at-hpc.md) `INFO-012`.

### Index

- [Run a flow from a host program](/packages/runner/docs/breakdown/01-product/use-cases/headless/run-a-flow-from-a-host-program.md)
  `CP-057` owns the one-call host-program surface.
- [Start runs from a shell or pipeline](/packages/runner/docs/breakdown/01-product/use-cases/shell/start-runs-from-a-shell-or-pipeline.md)
  `CP-028` owns the `flow-runner` CLI surface and its exit behavior.
- [Running flows — local and at HPC](/packages/runner/docs/breakdown/05-operation/running-flows-local-and-at-hpc.md)
  `INFO-012` owns the local pool and HPC recipe shape.
