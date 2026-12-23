# Imaginary prepare → simulate → post-process flow

This small branching flow demonstrates normal execution, per-occurrence editing,
deterministic retries, failed execution, and selective inspection. The root
`simulations` input (default `2`) controls the branch count.

| Node | Behavior |
| --- | --- |
| `prepare_data` | Read `data/raw_measurements.csv`, drop bad rows, write `prepared.json`, and clean retired branch artifacts. |
| `simulate` | Apply a first-order lag model for one `run`; write `simulation_<run>/simulation.json`. Edit `gain`, `damping`, or the opt-in `force_failure`. |
| `postprocess` | Compare prediction with measurement and write `report.json` beside the simulation. |

`pipeline` returns a list of branch reports. `inspect_pipeline` initially exposes
only the `@node(auto_resolve=True)` `expand_branches` exploration point. These are the only
two root cards discovered from `flows.py`; public `stages.py` contains their domain
nodes and graph composition.

## Files and reading tour

Read `flows.py` first for the two roots, then `stages.py` for the public domain
nodes, branch submission, `gather` composition, and selective-resolution exploration.
The roots call `stages.submit_branches` and `stages.expand_branches` directly;
discovery still exposes only the two roots.

- `flows.py` — two public roots; only the roots become GUI cards.
- `stages.py` — public domain nodes and flow composition.
- `_support.py` — optional CSV parsing and filesystem cleanup internals; skip these
  when learning the package.
- `plan.json` — committed `flow-plan/4` structure for `pipeline`, with root
  `auto_resolve=true` and two branches.
- `data/raw_measurements.csv` — example input.

## Setup and launch

From the repository root:

```bash
./setup.sh
source .venv/bin/activate
seq-ext-gui --project-root packages/gui/examples/imaginary_flow
```

Open **http://127.0.0.1:8765**. Select `flows.py` in **Project files**. The
**Nodes** list contains only `pipeline` and `inspect_pipeline`.

Treat every root `out_dir` as scratch. The example rewrites `prepared.json`,
`simulation_<run>/simulation.json`, and `simulation_<run>/report.json` beneath
it. Use separate output directories for the journeys below to keep their files
unambiguous. GUI job metadata and run logs live separately under
`.seq_ext_gui/jobs/`.

## Guided journey 1: normal execution

### Import, edit, and execute

1. Select the `pipeline` card. Its default `auto_resolve=false` root starts
   root-only with zero child node bodies.
2. Click **Import plan** and choose this example's `plan.json`. Import selects
   the real `pipeline` root and automatically reconciles its committed inputs,
   occurrence parameters, and policies. The committed root `auto_resolve=true`
   exposes `prepare_data`, two `simulate` → `postprocess` branches, and `gather`.
   The flag is an authoritative root override in `overrides`; cached structure is
   only saved exploration. Alternatively, enable that override on the fresh root
   or explicitly Resolve it.
3. Select the root to edit root inputs. Set `out_dir` to `_out_demo`. Change
   `simulations` to rebuild the graph with that many branches; wait for the
   debounced synchronization. Set it back to `2` for the default result.
4. Select one `simulate` occurrence in the graph. Its instance number is one-based:
   `simulate #1` has read-only `run=0` and writes `simulation_0`. Edit `gain` or
   `damping`. Select a `postprocess` occurrence to edit `threshold`. Path inputs,
   `run`, and the prepared branch count are read-only because the code binds them.
5. Click **Execute**. Independent branches can run concurrently. Completion
   applies the post-execution plan and reveals actual executed children, while
   run states map by exact occurrence identity. The returned result is one report
   dictionary per branch, ordered by branch.

The default run has execution status `ok`. Each report contains `count`, `rmse`,
`max_error`, `threshold`, `within_tolerance`, and the `report` path. Expand run-log
records in the GUI or use **Open log** to inspect attempts, effective policies,
statuses, and the final `run_end` record.

**Execution status and domain verdict are different.** `within_tolerance` is
`max_error <= threshold` for one simulation; it is not node or run health. The
default threshold `0.1` gives `within_tolerance: true`. Set a `postprocess`
occurrence's `threshold` to `0.01` and execute to get `within_tolerance: false`
while execution remains `ok`: the comparison ran successfully, but the model was
outside tolerance.

Rerun first with `simulations=4`, then with `simulations=2`, using the same
`out_dir`. Preparation removes `simulation.json` and `report.json` for retired
indices `2` and above, then removes each retired `simulation_N` directory if
empty. Only these two example-owned filenames are deleted. Unknown files are
preserved and keep their directory in place; symlinked directories are skipped.
Other output-directory contents are not swept.

### Deterministic retry and failed-execution demonstration

1. Import `plan.json` again, set root `out_dir` to a fresh `_out_failure`, and wait
   for replanning.
2. Select `simulate #1`. Enable **force_failure**. Under its policy, set
   **retries** to `2` and leave **retry_delay_seconds** at `0.0`. Leave
   `simulate #2` unchanged.
3. Click **Execute** and inspect the run log.

`simulate #1` makes exactly three attempts. Attempts 1, 2, and 3 all have status
`error` and message `forced failure for simulation 0`. Its `postprocess #1` is
`skipped`; the other branch can succeed. The final `run_end` has status `error`,
and the GUI job/execution reports failure. The failed attempt writes no new
`simulation_0` artifact. Failure is permanent while `force_failure` is enabled:
there is no randomness, clock dependence, sleep, hidden state, or mutable attempt
counter. Import `plan.json` or disable the checkbox to restore normal execution.

## Guided journey 2: selective inspection

1. Select `inspect_pipeline`. Set root `out_dir` to a fresh `_out_inspection` and
   wait for synchronization. The plan starts root-only. Select the real root and
   click **Resolve node** to expose `expand_branches` without preliminary auto
   expansion. Composite Resolve leaves returned work pending; a later leaf
   Resolve executes only its required tasks.
2. Select `expand_branches` and click **Resolve node** (or double-click it). The
   same plan expands to seven nodes: the expander, `prepare_data`, two `simulate`,
   two `postprocess`, and `gather`. The inspection overlay distinguishes
   provisional resolved, unresolved, resolving, and stale occurrences without
    adding those values to `flow-plan/4`. This expansion executes none of those
   implementation stages, creates no `out_dir`, and writes no run log.
3. Select `simulate #1`, set `gain` to `0.5`, leave `force_failure` disabled, and
   click **Resolve node**. Resolution first executes its `prepare_data`
   dependency, then only this simulation occurrence. The editor shows a
   provisional path ending in `simulation_0/simulation.json`.
4. Inspect the filesystem: `_out_inspection/prepared.json` and
   `_out_inspection/simulation_0/simulation.json` exist, and the model's `gain`
   is `0.5`. `simulation_1` does not exist. No `report.json` exists because no
   `postprocess` occurrence was resolved. Preparation still applies the retired-
   branch cleanup described above.
5. Optionally resolve `postprocess #1`. This writes only its
   `simulation_0/report.json` and shows the report, including
   `within_tolerance`, as its provisional value. The other branch remains
   unresolved.

Selective resolution **executes the selected node and unresolved dependencies**
and can write files. It is not a dry run, but it never writes a run log. A later
**Execute** runs the flow as a fresh execution and writes a run log. The
`auto_resolve` checkbox controls whether an occurrence is eligible for automatic exploration
resolution; it does not add another execution model.

## CLI equivalent

Run the committed default plan from this directory after activating the virtual
environment:

```bash
PYTHONPATH=. flow-runner plan.json --module flows --flow pipeline --log _out/runs
```

`PYTHONPATH=.` lets the console script import `flows`; `python -m
sequence_extensions.flow_runner` is equivalent. The CLI prints execution status
and the list of domain reports.
