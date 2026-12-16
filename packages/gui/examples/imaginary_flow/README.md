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

## What is here

- `flows.py` — the four `@node` functions (`prepare_data`, `simulate`,
  `postprocess`, and the `pipeline` root).
- `plan.json` — committed `flow-plan/3` defaults for the `pipeline` root,
  including the two default branches and the `simulations` root parameter.
- `data/raw_measurements.csv` — the input rows `prepare_data` reads.
- `__init__.py` — marks the sample as a package for the CLI fallback.

## Run it in the GUI

```bash
seq-ext-gui --project-root packages/gui/examples/imaginary_flow
```

Pick `flows.py`, click the `pipeline` node card, then press **Evaluate** to build
the default two-branch plan. To change the branch count, edit the root
`simulations` parameter and press **Evaluate** again to rebuild the plan before
pressing **Execute**. Edit `gain`, `damping`, or `threshold` on the node
occurrences and press **Execute**; each branch writes its own
`_out/simulation_<run>/` directory. `_out/` is gitignored scratch output.

## Run it from the CLI

```bash
cd packages/gui/examples/imaginary_flow
PYTHONPATH=. flow-runner plan.json --module flows --flow pipeline --log _out/runs
```

`PYTHONPATH=.` lets the console script import `flows` from this directory;
`python -m sequence_extensions.flow_runner ...` is equivalent. Import
`plan.json` in the GUI when you want the committed defaults as a starting
point; the CLI result is a list of the branch reports.
