# runner examples — run a plan from a file

Runnable tours for `sequence-extensions-runner`.
`packages/runner/tests/test_examples.py` executes them as part of `pytest`, so
the examples cannot drift from the library.

## `flow_runner/` — run from a plan file

One module of nodes plus a `flow-plan/2` JSON document; no driver script.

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

The duration and log filename vary per run; the four retried `simulate`
attempts add about a second because each case sleeps before its first failure.

Worth noticing:

- `plan.json` carries the root inputs, every node's effective policy, the
  edges, and the run options. `--module` names the code; `--flow` selects
  the root when the module has more than one node (it is not stored in the
  plan).
- `--log DIR` overrides the log location; `-` reads the plan from stdin.
  Check a node's signature before running — a mismatch is a config error
  (exit code 2) before anything starts.
- `--list` discovers `@node` functions by the marker the decorator stamps.
- Exit codes are cron/CI/SLURM friendly: `0` ok, `1` the run raised, `2`
  usage or config error.
- Set `fixed_clock` in the plan's `options` to make an identical run produce
  a byte-identical log, so a committed log stays clean in git.

See also the [runner reference](../docs/reference.md) for the CLI and headless
API, and [HPC recipes](../docs/hpc-recipes.md) for shell, CI, and embedding.
