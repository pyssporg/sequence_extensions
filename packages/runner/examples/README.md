# runner examples — run a plan from a file

Runnable tours for `sequence-extensions-runner`.
`packages/runner/tests/test_examples.py` executes them as part of `pytest`, so
the examples cannot drift from the library.

## `flow_runner/` — run from a plan file

One module of nodes plus a `flow-plan/4` structural JSON document, exercised
both through the `flow-runner` CLI and through the public headless run API.

### Headless API — `cli.py` over `headless_demo.py`

From the workspace root:

```bash
.venv/bin/python packages/runner/examples/cli.py
.venv/bin/python packages/runner/examples/cli.py headless-demo --project-dir DIR --plan FILE --log-dir DIR
```

`cli.py` is the command-line entry point for the runner examples. It owns the
argument parser, the default paths (`--project-dir` defaults to
`examples/flow_runner`, `--plan` to `PROJECT_DIR/plan.json`, and `--log-dir` to
`PROJECT_DIR/_out/runs`), the printed summary, and dispatch. The example logic
lives in `flow_runner/headless_demo.py` as small functions that take explicit
paths and return plain dictionaries; that module has no command-line entry
point.

The default run loads `flows.py` and the committed v4 `plan.json`, whose real
root selects `campaign`. It calls `run_flow(..., plan_only=True,
expand_auto=False)` for a strict structure-only restore with zero node-body
calls, then makes a separate Execute call. Execute recomposes fresh without a
preliminary Resolve, writes its log under `_out/runs`, and prints the
`HeadlessRun.to_dict()` projection.

```text
flow: campaign
plan schema: flow-plan/4
plan nodes: 10
plan_only run: None
run status: ok
result: {"cases": 4, "mean": 1.565, "passed": 2}
log: _out/runs/campaign-<UTC timestamp>-<run id>.jsonl
projection keys: flow_name, plan, run
```

The CLI enters the example project directory so the plan's relative `cases`
and `out_dir` paths resolve there; it writes `_out/sims/*.json`,
`_out/markers/*.failed-once`, and `_out/runs/*.jsonl` beside `flows.py`
(gitignored) and does not modify the committed `plan.json`. The log filename
varies per run.

### CLI — run from the plan file

```bash
cd packages/runner/examples/flow_runner
PYTHONPATH=. flow-runner --module flows --list
PYTHONPATH=. flow-runner plan.json --module flows --flow campaign --log _out/runs
```

`PYTHONPATH=.` lets the console script import `flows` from this directory.
`python -m sequence_extensions.flow_runner ...` is equivalent here because it
puts the current directory on `sys.path`.

```text
flows in flows:
  campaign  — Run every case through simulate and evaluate; return one verdict.
  evaluate  — Compare one simulated value to the tolerance.
  simulate  — Double the case value; fail once per case to exercise retries.
  summarize — Fan in the evaluations into one verdict.
flow campaign: ok (1026 ms)
log: _out/runs/campaign-<UTC timestamp>-<run id>.jsonl
result: {"cases": 4, "passed": 2, "mean": 1.565}
```

The CLI run also writes the simulated cases to `_out/sims/*.json` and the
one-shot failure markers to `_out/markers/*.failed-once`; `--log DIR` moves
only the run-log directory, not those outputs. `campaign` clears the markers at
campaign start, so a rerun repeats the retried `simulate` attempts and yields
the same verdict.

The duration and log filename vary per run; the four retried `simulate`
attempts add about a second because each case sleeps before its first failure.

Worth noticing:

- `plan.json` carries the real `campaign` root, authoritative inputs and
  overrides, cached occurrences, argument and gather edges, and returned
  exploration. `--module` names the code; `--flow` is optional and must match
  the v4 root.
- `--log DIR` overrides only the log directory; `-` reads the plan from stdin.
  Reruns clear `_out/markers` at campaign start, so retries happen every run.
  Check a node's signature before running — a mismatch is a config error
  (exit code 2) before anything starts.
- `--list` discovers `@node` functions by the marker the decorator stamps.
- Exit codes are cron/CI/SLURM friendly: `0` ok, `1` the run raised, `2`
  usage or config error.
- Executor settings (`max_workers`, `fixed_clock`, `log`, ...) belong to the
  caller's `FlowExecutor`, not the plan document.

See also the [runner reference](../docs/reference.md) for the CLI and headless
API, and [HPC recipes](../docs/hpc-recipes.md) for shell, CI, and embedding.
