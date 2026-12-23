# sequence_extensions

**Version:** 5.0.0 · **Python:** >=3.11

Higher-order function extensions for Python lists, dicts, and generators, plus a
futures library and a mini flow engine on it: deterministic parallel campaigns,
local or at HPC — retries, timeouts, and a JSON-lines run log that is the
executed truth of every run.

<p align="center">
  <img src="packages/gui/docs/assets/gui.png" width="1000" alt="sequence_extensions flow studio: the flow_runner campaign dependency graph, node parameters, and streamed run log after a successful Execute">
</p>

<p align="center"><em>Selecting a flow builds the dependency graph and plan automatically; Execute runs it and streams the run log — see <a href="packages/gui/docs/gui.md">packages/gui/docs/gui.md</a>.</em></p>

The workspace is organized into six distributions under `packages/`:

```
packages/
├── ext/           # sequence helpers (list_ext, dict_ext, gen_ext)
├── futures/       # the futures library (RecursiveFuture / RecursivePool / AttemptPolicy)
├── flow/          # the mini flow engine (node / FlowGraph / FlowExecutor / run log)
├── runner/        # the flow-runner headless API and CLI
├── gui/           # the optional local web GUI (seq-ext-gui)
└── umbrella/      # the sequence_extensions root facade
```

The listing is the dependency order. The one-way rule, the edges that exist
today, and the package boundaries live in
[`docs/architecture.md`](docs/architecture.md).

- `ext.list_ext` — an extended `list` class with functional helpers (`map`, `filter`, `reduce`, `window`, ...)
- `ext.dict_ext` — an extended `dict` class with functional helpers (`map`, `filter`, `reduce`, ...)
- `ext.gen_ext` — static helpers for generators (`to_list`, `iterate`)
- `futures` — the futures library: `RecursiveFuture` (step), `RecursiveGraph` (read-only relationships), `RecursivePool` (bounded evaluation), and `AttemptPolicy` (`sequence_extensions.futures`)
- `flow` — the flow engine: `@node` (retry, backoff, timeout, `auto_resolve`), `gather`, the mutable `FlowGraph`, `FlowExecutor` (lazy_root, construct, resolve, override, export_plan, run, audit log), and `RunLog`
- `flow_runner` — the `flow-runner` command: display current `flow-plan/4` overrides and exploration, then synchronize code for fresh execution

`ext` and `futures` names are re-exported from the package root; `flow` is imported
as its own package (`from sequence_extensions.flow import node, FlowExecutor`).
See the [umbrella reference](packages/umbrella/docs/reference.md) for the root facade and exports, or the per-package references for each surface.

## Contents

- [Installation](#installation)
- [Quickstart](#quickstart)
- [flow-runner](#flow-runner)
- [GUI](#gui)
- [Examples](#examples)
- [Documentation](#documentation)
- [Development](#development)
- [License](#license)

## Installation

Requires **Python >= 3.11**.

```
pip install sequence-extensions-flow
```

From source, install the packages together:

```
pip install packages/ext packages/futures packages/flow packages/runner packages/gui packages/umbrella
```

The base install has **zero runtime dependencies**: Python >= 3.11 and the
standard library only. The optional `gui` extra adds FastAPI, jsonschema, and
uvicorn for the local web GUI:

```
pip install "sequence-extensions-flow[gui]"
```

Each distribution also installs on its own:

```
pip install sequence-extensions-ext
pip install sequence-extensions-futures
pip install sequence-extensions-engine
pip install sequence-extensions-runner
pip install sequence-extensions-gui
```

The PyPI name `sequence-extensions` is held by an unrelated, older project
(0.1.4) that does not contain the flow engine. This project publishes as
`sequence-extensions-flow`; the import package is still
`sequence_extensions`.

## Quickstart

A node is a function with retry/backoff/timeout policy; `FlowExecutor` creates
the root handle with `lazy_root`, constructs the graph, resolves or exports it,
and runs it. Plain calls create lazy handles; evaluation
follows returned work, argument dependencies, and `gather`.

```python
from sequence_extensions.flow import FlowExecutor, gather, node


@node(retries=2, retry_delay_seconds=0.1, timeout=60.0)
def simulate(case: int) -> dict:
    return {"case": case, "score": case * 2}


@node
def campaign(cases: list[int]) -> list:
    sims = [simulate(c) for c in cases]  # plain call: returns a lazy handle
    return gather(sims)  # one value, awaited by the node


with FlowExecutor(max_workers=8, log="runs") as flow:
    run = flow.run(flow.construct(flow.lazy_root(campaign, [1, 2, 3])))
print(run.status, run.result, run.log)
```

Semantics, executor settings, and the plan document are in the
[flow reference](packages/flow/docs/reference.md); per-method API detail is in
the per-package references ([ext](packages/ext/docs/reference.md),
[futures](packages/futures/docs/reference.md), [flow](packages/flow/docs/reference.md),
[runner](packages/runner/docs/reference.md),
[umbrella](packages/umbrella/docs/reference.md)).

## flow-runner

The `flow-runner` command accepts only `flow-plan/4` override-and-exploration
documents against a workflow module. Root inputs, exact-identity overrides, and
explored returned relationships are authoritative; cached nodes, edges, and
effective metadata are display data only. Strict display restore is unvalidated
and invokes no node body. Resolve, permitted expansion, and Execute first
synchronize current code and explicit overrides; Execute then recomposes fresh
and writes the complete run log. Documents contain no outcomes or executor
setting, and every non-v4 marker fails as unsupported.

```
flow-runner PLAN.json --module MODULE [--flow NAME] [--log DIR]
flow-runner --module MODULE --list
```

```
$ flow-runner plan.json --module mypackage.flows --flow campaign
flow campaign: ok (1843 ms)
log: runs/campaign-20261016T110258-b0e4a12e.jsonl
result: {"count": 6, "mean_score": 0.71, "passed": 6, "all_passed": true}

$ flow-runner --module mypackage.flows --list   # nodes in the module, with docstrings
$ flow-runner - --module mypackage.flows --flow report < plan.json   # plan from stdin
```

A v4 plan's real root selects the flow; `--flow` is optional and must match it.
`--log DIR` sets the log location, which is not stored in the plan. Same entry point as a module:
`python -m sequence_extensions.flow_runner plan.json --module mypackage.flows`.
Exit codes: `0` the run succeeded, `1` the run raised, `2` usage or config error
(bad plan JSON or schema, missing or unknown flow, import failure, plan that
does not fit the flow) — cron/CI/SLURM friendly. Process pools are constructed
in code, and the runner drives thread-mode runs. `--module` names code to
import, so treat it as trusted code.

For Make, CI, and application-embedding recipes, see
[packages/runner/docs/hpc-recipes.md](packages/runner/docs/hpc-recipes.md).

## GUI

`sequence-extensions-flow` also ships `seq_ext_gui`, a local, offline web GUI
(behind the optional `gui` extra): selecting a flow synchronizes its plan and
dependency graph automatically, root edits preserve the current graph during
synchronization, and Resolve enlarges structure with provisional values held
outside the plan. Execute streams the run log, then applies the recomposed
post-execution view with overrides preserved and run records matched by exact
occurrence identity.
The GUI imports the engine; the engine never imports the GUI and stays
zero-dependency.

```bash
./setup.sh                    # venv at .venv, all packages installed editable
source .venv/bin/activate
seq-ext-gui --project-root packages/gui/examples/imaginary_flow
# open http://127.0.0.1:8765
```

See [packages/gui/docs/gui.md](packages/gui/docs/gui.md) for the walkthrough, options, and the wire
contract, and [packages/gui/docs/gui-architecture.md](packages/gui/docs/gui-architecture.md) for the
implementation narrative and subprocess protocol.

## Examples

The runnable examples live beside the package that owns them. Each package's
`examples/` modules hold small, single-purpose functions that take explicit
inputs and return plain values; `examples/cli.py` owns argument parsing,
dispatch, and printing. The flow set is ordered as a public-interface tour,
starting with the IMP-040 graph/executor overview. They are part of the test
suite, so they cannot drift from the code.

| Example | What it shows |
| --- | --- |
| [`packages/ext/examples/`](packages/ext/examples/) | `list_ext`, `dict_ext`, `KeyValueTuple`, and `gen_ext` functions; `cli.py` groups by selector |
| [`packages/futures/examples/`](packages/futures/examples/) | `RecursiveFuture` / `RecursiveGraph` / `RecursivePool` and attempt-policy functions |
| [`packages/flow/examples/`](packages/flow/examples/) | ordered public-interface tour: `overview.py` (IMP-040), `inspection.py`, `planning.py`, `graph_members.py`, `gather_shapes.py`, `policies.py`, `run_log.py`, `process_nodes.py`, `shared_pool.py`, `cancel.py`, `campaign.py` |
| [`packages/runner/examples/`](packages/runner/examples/) | the plan-file `flow-runner` setup and the headless run API in small `headless_demo.py` functions |
| [`packages/gui/examples/imaginary_flow/`](packages/gui/examples/imaginary_flow) | the GUI sample project, with a branching `simulations` root input and the `inspect_pipeline` frontier that resolves in the GUI |

```bash
.venv/bin/python packages/ext/examples/cli.py
.venv/bin/python packages/futures/examples/cli.py
.venv/bin/python packages/flow/examples/cli.py
.venv/bin/python packages/flow/examples/cli.py overview --out /tmp/flow-demo
.venv/bin/python packages/runner/examples/cli.py
cd packages/runner/examples/flow_runner && PYTHONPATH=. flow-runner plan.json --module flows --flow campaign --log /tmp/runner
```

The CLIs take selectors or `--out` where useful; the flow CLI defaults to the
gitignored `packages/flow/examples/_out/<name>` tree, the runner headless demo
writes under `_out/runs`, and `flow-runner` writes `_out/sims` and `_out/markers`
under the example directory. Scratch output stays under gitignored `_out` trees.
See the examples README beside each package for the walkthrough
and expected output: [ext](packages/ext/examples/README.md),
[futures](packages/futures/examples/README.md), [flow](packages/flow/examples/README.md),
[runner](packages/runner/examples/README.md), and the
[GUI sample](packages/gui/examples/imaginary_flow/README.md).

## Documentation

Each distribution under `packages/` owns its README, reference, and breakdown.

- [packages/ext/README.md](packages/ext/README.md) — sequence helpers; [reference](packages/ext/docs/reference.md); [breakdown](packages/ext/docs/breakdown/README.md).
- [packages/futures/README.md](packages/futures/README.md) — the futures library; [reference](packages/futures/docs/reference.md); [breakdown](packages/futures/docs/breakdown/README.md).
- [packages/flow/README.md](packages/flow/README.md) — the mini flow engine; [reference](packages/flow/docs/reference.md); [breakdown](packages/flow/docs/breakdown/README.md).
- [packages/runner/README.md](packages/runner/README.md) — the headless runner and CLI; [reference](packages/runner/docs/reference.md); [breakdown](packages/runner/docs/breakdown/README.md).
- [packages/gui/README.md](packages/gui/README.md) — the local web GUI; [breakdown](packages/gui/docs/breakdown/README.md).
- [packages/umbrella/README.md](packages/umbrella/README.md) — the umbrella distribution; [reference](packages/umbrella/docs/reference.md); [product breakdown](packages/umbrella/docs/breakdown/README.md).
- [packages/runner/docs/hpc-recipes.md](packages/runner/docs/hpc-recipes.md) — Make, CI, application-embedding, and simulator recipes.
- [CONTRIBUTING.md](CONTRIBUTING.md) — development setup, tests, lint, and the pull-request process.

## Development

Bootstrap every package editable, plus the dev and GUI extras, with the setup
script (or the equivalent pip command):

```bash
./setup.sh
# or
pip install -e packages/ext -e packages/futures -e packages/flow \
  -e packages/runner -e packages/gui -e packages/umbrella
```

Run the suite from the repository root with `pytest` (the 90% coverage floor is
enforced on the engine; the GUI suite is excluded from it) and the GUI suite
with `pytest packages/gui/tests`. Lint with `ruff check packages tests`.
See [CONTRIBUTING.md](CONTRIBUTING.md) for the full test, coverage, lint, and
format commands.

## License

MIT
