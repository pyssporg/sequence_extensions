# sequence_extensions

**Version:** 4.0.0 · **Python:** >=3.11

Higher-order function extensions for Python lists, dicts, and generators, plus a
futures library and a mini flow engine on it: deterministic parallel campaigns,
local or at HPC — retries, timeouts, and a JSON-lines run log that is the
executed truth of every run.

<p align="center">
  <img src="packages/gui/docs/assets/gui.png" width="1000" alt="sequence_extensions flow studio: the flow_runner campaign dependency graph, node parameters, and streamed run log after a successful Execute">
</p>

<p align="center"><em>Evaluate builds the dependency graph and plan; Execute runs it and streams the run log — see <a href="packages/gui/docs/gui.md">packages/gui/docs/gui.md</a>.</em></p>

The workspace is organized into six distributions under `packages/`:

```
packages/
├── ext/           # sequence helpers (list_ext, dict_ext, gen_ext)
├── futures/       # the futures library (GraphFuture / GraphPool / ProcessFuture)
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
- `ext.gen_ext` — static helpers for generators (`to_list`, `recursive_gen`)
- `futures` — the futures library: `GraphFuture` / `GraphPool` dependency graphs, `ProcessFuture`, and the future mechanics (`sequence_extensions.futures`)
- `flow` — the flow engine: `@node` (retry, backoff, timeout, `auto_resolve`, `.submit()`), `gather`, the mutable `FlowGraph`, `FlowExecutor` (construct, resolve, override, export, run, audit log), and `RunLog`
- `flow_runner` — the `flow-runner` command: run a `flow-plan/3` JSON plan against a module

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

A node is a function with retry/backoff/timeout policy; `FlowExecutor` constructs
the graph, resolves or exports it, and runs it. Plain calls are sequential,
`.submit()` is concurrent, and futures passed as arguments are dependency edges.

```python
from sequence_extensions.flow import FlowExecutor, gather, node


@node(retries=2, retry_delay_seconds=0.1, timeout=60.0)
def simulate(case: int) -> dict:
    return {"case": case, "score": case * 2}


@node
def campaign(cases: list[int]) -> list:
    sims = [simulate.submit(c) for c in cases]  # .submit(): concurrent
    return gather(sims)  # one value, awaited by the node


with FlowExecutor(max_workers=8, log="runs") as flow:
    run = flow.run(flow.construct(campaign, [1, 2, 3]))
print(run.status, run.result, run.log)
```

Semantics, executor settings, and the plan document are in the
[flow reference](packages/flow/docs/reference.md); per-method API detail is in
the per-package references ([ext](packages/ext/docs/reference.md),
[futures](packages/futures/docs/reference.md), [flow](packages/flow/docs/reference.md),
[runner](packages/runner/docs/reference.md),
[umbrella](packages/umbrella/docs/reference.md)).

## flow-runner

The `flow-runner` command runs a `flow-plan/3` JSON document against a workflow
module. The module is named on the command line; the plan carries the root
inputs, every node's parameters and effective policy, `auto_resolve`, and the
edges, with no executor setting.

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

`--flow` selects the root; when the module defines exactly one node it is used
without a choice. Flow selection is never stored in the plan. `--log DIR`
overrides the plan's log location, which is also not stored. Same entry point as
a module: `python -m sequence_extensions.flow_runner plan.json --module
mypackage.flows`. Exit codes: `0` the run succeeded, `1` the run raised, `2`
usage or config error (bad plan JSON or schema, missing or unknown flow, import
failure, plan that does not fit the flow) — cron/CI/SLURM friendly. Process
pools are constructed in code, and the runner drives thread-mode runs. A plan
names a module to import, so treat it as trusted code.

For Make, CI, and application-embedding recipes, see
[packages/runner/docs/hpc-recipes.md](packages/runner/docs/hpc-recipes.md).

## GUI

`sequence-extensions-flow` also ships `seq_ext_gui`, a local, offline web GUI
(behind the optional `gui` extra): preview a flow's dependency graph, edit plan
parameters and per-node policy, execute, and watch the run log stream. The GUI
imports the engine; the engine never imports the GUI and stays zero-dependency.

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

The runnable examples live beside the package that owns them: one small,
self-contained program per aspect, plus a plan-file `flow-runner` setup and a
GUI sample project. They are part of the test suite, so they cannot drift from
the code.

| Example | What it shows |
| --- | --- |
| [`packages/ext/examples/sequences.py`](packages/ext/examples/sequences.py) | `list_ext`, `dict_ext`, `KeyValueTuple`, `gen_ext` |
| [`packages/futures/examples/graph_futures.py`](packages/futures/examples/graph_futures.py) | `GraphFuture` / `GraphPool`: DAGs, chaining, errors, timeouts |
| [`packages/futures/examples/attempts.py`](packages/futures/examples/attempts.py) | `GraphFuture` attempt policy: timeout, retries, `on_attempt`, `guard`, `cancel()` |
| [`packages/futures/examples/process_future.py`](packages/futures/examples/process_future.py) | `ProcessFuture`: process boundary, timeout kill, retries, `cancel()` / `kill()` |
| [`packages/futures/examples/mechanics.py`](packages/futures/examples/mechanics.py) | `mechanics`: `run_with_timeout`, `errors_as_values`, `settle_result`, `chain`, `cancel_pending`, `collect`, `wait_all` |
| [`packages/flow/examples/campaign.py`](packages/flow/examples/campaign.py) | `FlowExecutor`, `@node`, `.submit()`, dependency edges, `gather`, retries, run log |
| [`packages/flow/examples/policies.py`](packages/flow/examples/policies.py) | retries/backoff, policy override, timeouts, skipped dependencies |
| [`packages/flow/examples/run_log.py`](packages/flow/examples/run_log.py) | `RunLog.records` / `filter` / `summarize`, fixed clock, `log=None` |
| [`packages/flow/examples/process_nodes.py`](packages/flow/examples/process_nodes.py) | `FlowExecutor(process_workers=...)` for CPU-bound fan-out |
| [`packages/flow/examples/cancel.py`](packages/flow/examples/cancel.py) | `FlowExecutor.run(graph, cancel=...)` cooperative cancellation and its log |
| [`packages/flow/examples/plan_workflow/plan_workflow.py`](packages/flow/examples/plan_workflow/plan_workflow.py) | the `flow-plan/3` document: export, override, and rerun |
| [`packages/runner/examples/flow_runner/`](packages/runner/examples/flow_runner) | the plan-file `flow-runner` command and the headless run API (`headless_demo.py`) |
| [`packages/gui/examples/imaginary_flow/`](packages/gui/examples/imaginary_flow) | the GUI sample project |

```bash
python packages/flow/examples/campaign.py --out /tmp/campaign
python packages/flow/examples/policies.py --out /tmp/policies
python packages/futures/examples/attempts.py
python packages/runner/examples/flow_runner/headless_demo.py
cd packages/runner/examples/flow_runner && PYTHONPATH=. flow-runner plan.json --module flows --flow campaign --log /tmp/runner
```

The standalone Python tours take `--out` where they write scratch files (the
plan workflow defaults to its committed `artifacts/`); the runner takes `--log`
and its flow writes `_out/sims` and `_out/markers` under the example directory.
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
