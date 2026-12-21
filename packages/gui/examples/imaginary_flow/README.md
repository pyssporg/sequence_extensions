# Imaginary prepare → simulate → post-process flow with fan-out

A tiny branching flow used as a GUI example; the root input `simulations`
(default `2`) controls how many simulation branches run:

| Node | What it does |
| --- | --- |
| `prepare_data` | Read `data/raw_measurements.csv`, drop bad rows, write `_out/prepared.json`. |
| `simulate` | Apply a first-order lag model for one `run`; write `_out/simulation_<run>/simulation.json`. `gain` and `damping` are editable node parameters. |
| `postprocess` | Compare prediction to measurement, write `report.json` beside the simulation, and return the verdict. |

`pipeline` prepares the data once, submits one `simulate` → `postprocess`
branch per simulation, and returns `gather(...)` as a list of branch reports.
The default GUI graph is `root → prepare_data → two {simulate → postprocess}
pairs → gather`.

`inspect_pipeline` is the inspectable root: it submits only the
`@node(auto_resolve=True)` `expand_branches` frontier, so a caller can resolve
it selectively or override branch parameters before expansion. Selecting
`inspect_pipeline` auto-plans and shows only that frontier; selecting
`expand_branches` and pressing **Resolve node** (or double-clicking it) expands
it into the 7-node branch graph without writing a run log, and selecting a child
and resolving it shows its provisional resolved value. The right-hand node editor
also toggles the selected occurrence's `auto_resolve` flag in the plan.

## What is here

- `flows.py` — the `@node` functions (`prepare_data`, `simulate`,
  `postprocess`, `expand_branches`, and the `pipeline` and `inspect_pipeline`
  roots).
- `inspection.py` — `selective_expansion` (resolve the frontier and report the
  expanded graph) and `override_and_resolve` (override the expander and one
  branch occurrence, then resolve).
- `inspect_cli.py` — CLI that prints the selective-resolution and
  argument-override facts as JSON.
- `plan.json` — committed `flow-plan/3` defaults for the `pipeline` root,
  including the two default branches and the `simulations` root parameter.
- `data/raw_measurements.csv` — the input rows `prepare_data` reads.
- `__init__.py` — marks the sample as a package for the CLI fallback.

## Run it in the GUI

```bash
seq-ext-gui --project-root packages/gui/examples/imaginary_flow
```

Pick `flows.py`, click the `pipeline` node card; selecting it builds the default
two-branch plan automatically. To change the branch count, edit the root
`simulations` parameter; the plan auto-replans after a short debounce to rebuild
it before pressing **Execute**. The GUI lets you edit root `simulations` and the
node occurrence parameters `gain`, `damping`, and `threshold`; `run` and path
parameters are bound by the flow and shown read-only. Edit those node
occurrences and press **Execute**; each branch writes its own
`_out/simulation_<run>/` directory. `_out/` is gitignored scratch output.

To inspect and resolve selectively, select the `inspect_pipeline` node card; it
auto-plans and the graph shows only `expand_branches`. Select `expand_branches`
and press **Resolve node** or double-click it with the left button to expand the
plan to 7 nodes: `expand_branches`, `prepare_data`, two `simulate`, two
`postprocess`, and `gather`. Select a child node, optionally edit its parameters
(for example `simulate` #1 `gain` to 0.5) and toggle its `auto_resolve` checkbox,
then resolve it to show its provisional resolved value in the editor and graph;
the resolved branch writes its `simulation_0` file while the other branch stays
unresolved. Resolve writes no run log; only **Execute** writes one.

## Run it from the CLI

```bash
cd packages/gui/examples/imaginary_flow
PYTHONPATH=. flow-runner plan.json --module flows --flow pipeline --log _out/runs
```

`PYTHONPATH=.` lets the console script import `flows` from this directory;
`python -m sequence_extensions.flow_runner ...` is equivalent. Import
`plan.json` in the GUI when you want the committed defaults as a starting
point; the CLI result is a list of the branch reports.

## Selective resolution and argument override

From the repo root, run the inspection CLI (default out dir is the sample
`_out`):

```bash
.venv/bin/python packages/gui/examples/imaginary_flow/inspect_cli.py --out-dir /tmp/imp
```

It prints JSON with two facts blocks:

- `selective_expansion`: `initial_nodes` is `["expand_branches"]`,
  `auto_resolve` is `true`, resolving adds 7 nodes and 2 branches, and
  `prepare_value` is `null`.
- `override_and_resolve`: `initial_branches` is 2, overriding
  `expand_branches.simulations` from 2 to 3 yields `override_branches` 3, and
  overriding `simulate#1.gain` to 0.5 resolves only that occurrence
  (`branch_gain` 0.5, `branch_provisional` true) while `simulate#2` stays
  unresolved (`unresolved_branch_value` null).
