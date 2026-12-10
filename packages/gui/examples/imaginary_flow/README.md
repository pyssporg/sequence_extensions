# Imaginary prepare → simulate → post-process flow

A tiny three-stage flow used as a GUI example:

| Node | What it does |
| --- | --- |
| `prepare_data` | Read `data/raw_measurements.csv`, drop bad rows, write `_out/prepared.json`. |
| `simulate` | Apply a first-order lag model; `gain` and `damping` are editable node parameters. |
| `postprocess` | Compare prediction to measurement, write `_out/report.json`, return the verdict. |

`pipeline` submits the three nodes in order, so the graph in the GUI is the
chain `prepare_data → simulate → postprocess`.

## What is here

- `flows.py` — the four `@node` functions (`prepare_data`, `simulate`,
  `postprocess`, and the `pipeline` root).
- `plan.json` — committed `flow-plan/2` defaults for the `pipeline` root.
- `data/raw_measurements.csv` — the input rows `prepare_data` reads.
- `__init__.py` — marks the sample as a package for the CLI fallback.

## Run it in the GUI

```bash
seq-ext-gui --project-root packages/gui/examples/imaginary_flow
```

Pick `flows.py`, click the `pipeline` node card, then press **Evaluate**. Edit
`gain`, `damping`, or `threshold` on the nodes and press **Execute**. `_out/`
is gitignored scratch output.

## Run it from the CLI

```bash
cd packages/gui/examples/imaginary_flow
PYTHONPATH=. flow-runner plan.json --module flows --flow pipeline --log _out/runs
```

`PYTHONPATH=.` lets the console script import `flows` from this directory;
`python -m sequence_extensions.flow_runner ...` is equivalent. Import
`plan.json` in the GUI when you want the committed defaults as a starting
point.
