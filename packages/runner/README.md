# flow_runner — headless API and CLI

The headless way to drive the [flow engine](../flow/README.md) from outside
Python: run a `flow-plan/3` plan against a module and return a `HeadlessRun`,
resolve a selected node occurrence or the `auto_resolve` frontier into a
`HeadlessInspection` without a run log, list a module's nodes, or embed the
headless API in a host program. It consumes
the `flow-plan/3` document and does not re-implement the engine.

- Import path: `sequence_extensions.flow_runner`; entry point `flow-runner`.
- Code: [`src/sequence_extensions/flow_runner/`](src/sequence_extensions/flow_runner/).
- Tests: [`tests/`](tests/).
- Details: [reference](docs/reference.md), the [flow reference](/packages/flow/docs/reference.md),
  and [HPC recipes](docs/hpc-recipes.md).
- Runnable tour: [`examples/flow_runner/`](examples/flow_runner/) and its
  [`examples/README.md`](examples/README.md).

## Run the example

From `packages/runner/examples/flow_runner/`:

```bash
PYTHONPATH=. flow-runner --module flows --list
PYTHONPATH=. flow-runner plan.json --module flows --flow campaign --log _out/runs
```

`PYTHONPATH=.` makes the example's `flows` module importable by the console
script. `python -m sequence_extensions.flow_runner ...` from the same directory
is equivalent because it puts the current directory on `sys.path`.

The same example also demonstrates the headless API from the workspace root:

```bash
.venv/bin/python packages/runner/examples/cli.py
```

`examples/cli.py` parses arguments, defaults paths under the gitignored `_out/`
beside the example, prints the summary, and dispatches to the small functions
in `examples/flow_runner/headless_demo.py`, which take explicit project, plan,
and log paths and return plain dictionaries. The run loads the module, selects
`campaign`, gates `plan.json`, runs `plan_only` and a real run, and projects
`HeadlessRun.to_dict()`. Use `--project-dir`, `--plan`, and `--log-dir` to
override the defaults. Expected output and the scratch layout are in
[`examples/README.md`](examples/README.md).

## Boundaries

`flow-plan/3` is the one document that crosses the runner's border: the runner
reads it, checks its schema, and runs it. Its shape is owned by the engine in
[flow-plan/3 is the graph contract](/packages/flow/docs/breakdown/02-architecture/flow-plan-3-is-the-wire-contract.md).

## Breakdown

The runner breakdown is [package breakdown](/packages/runner/docs/breakdown/README.md) and is authoritative for this package. Product-wide state stays in the [umbrella breakdown](/packages/umbrella/docs/breakdown/README.md).
