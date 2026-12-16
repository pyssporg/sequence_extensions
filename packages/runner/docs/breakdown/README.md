# Runner — headless run API and `flow-runner` CLI

This folder is the breakdown record for `sequence_extensions.flow_runner`: what the runner is for, what a caller must be able to do with it, and how it runs in practice. Enter through `INDEX.md` to reach the layer whose question matches yours.

Why the package exists as the core run API beside its adapters, and what it refuses to become, is owned by (Why the runner exists) `INFO-057`. The engine's own architecture and semantics stay in the flow package breakdown; the workspace layer order stays outside this package breakdown.

The runner drives a `flow-plan/3` run from outside the flow code. It owns the host-side steps around the engine: load the module, select the root node, gate the plan document, execute, and project the result. It depends on `sequence-extensions-engine`; the one-way layer order is the workspace architecture.

The package is `sequence_extensions.flow_runner`; the reusable API is `sequence_extensions.flow_runner.headless`. That API provides `HeadlessRun` (selected flow, plan, and run), `load_flow_module` (imports a module and finds its `@node` functions), `select_flow` (resolves the root node from a name or the module's only node), `require_plan_document` (checks a `flow-plan/3` document before execution), `run_flow` (runs one flow and returns a `HeadlessRun`), and `find_nodes` (lists a module's nodes); `main` is the CLI entry point behind the `flow-runner` script. Exit codes are `0` success, `1` run failure, and `2` usage or configuration error. The API is documented in `reference.md` and the recipe walkthrough in `hpc-recipes.md`, both beside this tree.

The runner is a thin adapter over `sequence_extensions.flow` (`FlowExecutor`, `FlowGraph`, `Run`, `RunLog`). The CLI parses arguments, reads the plan, words the output, and maps exit codes, then calls the headless API. No engine logic is copied here: the plan schema, execution, node policy, and run log stay in the engine.

Source lives in `packages/runner/src/sequence_extensions/flow_runner/`: `headless.py` is the reusable API, `__init__.py` is the `flow-runner` CLI over `headless.run_flow` with plan JSON loading, the `--flow`/`--log` flags, and exit-code mapping, `_discovery.py` finds a module's nodes through the `__node__` marker, and `__main__.py` is the `python -m sequence_extensions.flow_runner` entry. The distribution is `sequence-extensions-runner`, declared in `packages/runner/pyproject.toml`, and it installs the `flow-runner` script.

Tests live in `packages/runner/tests/`: `test_headless.py` covers the API, `test_runner.py` the CLI, and `test_examples.py` the runnable examples under `packages/runner/examples/` (`examples/cli.py` is their command-line entry point over the small functions in `examples/flow_runner/headless_demo.py`). Run `pytest packages/runner/tests`; the suite level is `level_component`.

Install through the umbrella `sequence-extensions-flow`, which depends on this distribution, or directly with `pip install sequence-extensions-runner`. Run `flow-runner plan.json --module mypackage.flows --flow campaign` or list flows with `flow-runner --module mypackage.flows --list`. Local and HPC operating shape is (Running flows — local and at HPC) `INFO-012`; the one-call host-program surface is `CP-057` and the `flow-runner` CLI surface and exit behavior is `CP-028` in `01-product/use-cases/`.
