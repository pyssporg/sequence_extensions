# flow examples — the mini flow engine

Runnable tours for `sequence-extensions-engine`.
`packages/flow/tests/test_examples.py` executes each `main()` as part of
`pytest`, so examples cannot drift from the library.

Run from the repository root:

```bash
python packages/flow/examples/campaign.py --out /tmp/campaign
python packages/flow/examples/policies.py --out /tmp/policies
python packages/flow/examples/run_log.py --out /tmp/run-log
python packages/flow/examples/plan_workflow/plan_workflow.py --out /tmp/plan-workflow
python packages/flow/examples/process_nodes.py --out /tmp/process-nodes
python packages/flow/examples/cancel.py --out /tmp/cancel
```

File-writing scripts accept `--out` (default `<this directory>/_out/<name>`);
that output is scratch. `plan_workflow.py` defaults to its `artifacts/`
directory beside the example (the committed example artifacts); pass `--out`
to write a scratch set instead. No example needs a network, simulator, or
service. In the output blocks below, `duration_ms`, `<UTC timestamp>`, and
`<run id>` vary per run.

## `campaign.py` — the core flow shape

Discover cases, fan out simulations, evaluate each sim, and fan in one verdict.
Each case fails its first attempt, exercising retries. It uses `FlowExecutor`
keywords (`max_workers`, `log`), plain calls for sequential work, `.submit()`
for concurrency, `gather` for shape-preserving fan-in, and `RunLog.summarize` /
`RunLog.filter` to read the log. Returning a `Path` logs path plus sha256.

```text
status:  ok
result:  {'cases': 4, 'passed': 2, 'mean_score': 0.78}
attempt: 1, duration_ms: <ms>
retried: 4 simulate attempts (one per case)
log:     /tmp/campaign/runs/campaign-<UTC timestamp>-<run id>.jsonl
nodes:   [['campaign', 'count_cases'], ['campaign', 'simulate'], ['campaign', 'evaluate'], ['campaign', 'summarize'], ['campaign']]
```

## `policies.py` — retries, timeouts, policy override, failure

Shows an explicit `@node(retries=2)`, a policy override through
`flow.override(..., policy=...)`, a node timeout recorded as `timeout` and
raised as `TimeoutError`, and a failed dependency recorded `skipped` with
reason `dependency failed` while the raised exception carries `.run`.

```text
retries:     ['error', 'error', 'ok'] -> 3
override:    ['error', 'ok'] -> 2
timeout:     {'error': 'TimeoutError', 'node': 'too_slow', 'statuses': ['timeout']}
failure:     {'error': 'deliberate failure', 'run_status': 'error', 'skip_reason': 'dependency failed'}
```

## `run_log.py` — reading the executed truth

Runs the same flow twice with `fixed_clock=True` and checks byte-identical
logs. It also shows `RunLog.records`, `filter`, `summarize`, `summary=True`
(counts instead of items), and `log=None` (no file). Run comparison is external
on the plain JSON lines.

```text
fixed logs byte-identical: True
records equal:            True
records:                  9
ok node records:          7
square records:           6
summary:                  log_demo-fixed ok
summary-mode args:        {'type': 'list', 'len': 20}
quiet log:                None
```

## `plan_workflow/plan_workflow.py` — inspect, override, export, load

Constructs a graph, exports a `flow-plan/3` inspection document (no per-node
values) to `plan.json`, overrides one occurrence by identity (`score` instance
1, `scale=2`), exports the value-bearing plan to `plan.override.json`, runs it,
and loads `plan.json` for a second run. With no `--out`, it writes under the
example's `artifacts/` directory; `--out` redirects every artifact to scratch.
Plans carry no executor setting and are compared with ordinary text tools.

```text
nodes:     ['score', 'score', 'score', 'gather', 'total']
status:  ok
result:  {'count': 3, 'total': 14.0}
log:     /tmp/plan-workflow/logs/campaign-fixed.jsonl
records:  7
```

## `process_nodes.py` — process-backed attempts

`FlowExecutor(process_workers=2)` runs each submitted attempt in a fresh
`spawn` child; the example reports the results and the per-child worker names
from the log. The script has an `if __name__ == "__main__":` guard because of
spawn.

```text
status:  ok
results: [21333253333400000, 21333253333400000, 21333253333400000, 21333253333400000]
workers: ['proc-SpawnProcess-1', 'proc-SpawnProcess-2', 'proc-SpawnProcess-3', 'proc-SpawnProcess-4']
log:     /tmp/process-nodes/runs/cpu_campaign-<UTC timestamp>-<run id>.jsonl
```

## `cancel.py` — cooperative cancellation

Passes a caller-owned `threading.Event` to `FlowExecutor.run(graph, cancel=...)`.
A gated node starts, then the caller sets the event; the running node and root
record `cancelled`, queued dependents record `skipped` with reason `cancelled`,
and the `Run` returns with `status="cancelled"` instead of raising. The log
holds the complete cancelled account.

```text
status:  cancelled
nodes:   [('gated', 'cancelled'), ('cancel_demo', 'cancelled'), ('after', 'skipped'), ('pending', 'skipped')]
skipped: ['cancelled', 'cancelled']
log:     /tmp/cancel/runs/cancel_demo-<UTC timestamp>-<run id>.jsonl
```
