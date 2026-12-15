# flow examples — the mini flow engine

Runnable tours for `sequence-extensions-engine`. `tests/test_examples.py`
executes each `main()` as part of `pytest`, so examples cannot drift from the
library.

Run from the repository root:

```bash
python packages/flow/examples/campaign.py --out /tmp/campaign
python packages/flow/examples/policies.py --out /tmp/policies
python packages/flow/examples/run_log.py --out /tmp/run-log
python packages/flow/examples/plan_workflow/plan_workflow.py
python packages/flow/examples/process_nodes.py --out /tmp/process-nodes
```

File-writing scripts accept `--out` (default `<this directory>/_out/<name>`);
that output is scratch. `plan_workflow.py` defaults to its `artifacts/`
directory beside the example. No example needs a network, simulator, or
service.

## `campaign.py` — the core flow shape

Discover cases, fan out simulations, evaluate each sim, and fan in one verdict.
Each case fails its first attempt, exercising retries. It uses `FlowExecutor`
keywords (`max_workers`, `log`), plain calls for sequential work, `.submit()`
for concurrency, `gather` for shape-preserving fan-in, and `RunLog.summarize` /
`RunLog.filter` to read the log. Returning a `Path` logs path plus sha256.

## `policies.py` — retries, timeouts, policy override, failure

Shows an explicit `@node(retries=2)`, a policy override through
`flow.override(..., policy=...)`, a node timeout recorded as `timeout` and
raised as `TimeoutError`, and a failed dependency recorded `skipped` with
reason `dependency failed` while the raised exception carries `.run`.

## `run_log.py` — reading the executed truth

Runs the same flow twice with `fixed_clock=True` and checks byte-identical
logs. It also shows `RunLog.records`, `filter`, `summarize`, `summary=True`
(counts instead of items), and `log=None` (no file). Run comparison is external
on the plain JSON lines.

## `plan_workflow/plan_workflow.py` — inspect, override, export, load

Constructs a graph, exports a `flow-plan/3` inspection document (no per-node
values), overrides one occurrence by identity (`score` instance 1, `scale=2`),
exports the value-bearing plan, runs it, and loads the saved plan for a second
run. Plans carry no executor setting and are compared with ordinary text tools.

## `process_nodes.py` — process-backed attempts

`FlowExecutor(process_workers=2)` runs each submitted attempt in a fresh
`spawn` child; the example reports the results and the per-child worker names
from the log. The script has an `if __name__ == "__main__":` guard because of
spawn.
