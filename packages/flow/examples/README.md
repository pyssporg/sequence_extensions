# flow examples — the mini flow engine

Runnable, ordered tours for `sequence-extensions-engine`. Each example is a
small function that returns plain facts; every function takes explicit paths
and settings and contains no `argparse`, `main`, printing, or `__main__` guard.
`cli.py` owns argument handling, printing, and dispatch, and
`packages/flow/tests/test_examples.py` executes the functions and the CLI as
part of `pytest`.

Run from the repository root:

```bash
# run every example in order; outputs go to packages/flow/examples/_out/<name>
.venv/bin/python packages/flow/examples/cli.py

# named examples, explicit output root, explicit settings
.venv/bin/python packages/flow/examples/cli.py overview --out /tmp/flow-demo --workers 1
.venv/bin/python packages/flow/examples/cli.py inspection_frontier open_one_node
.venv/bin/python packages/flow/examples/cli.py process_workers --out /tmp/flow-demo --size 200000
```

`--out` is an output root: each selected example writes under
`<out>/<name>`. The default root is the gitignored
`packages/flow/examples/_out`. `--workers` overrides each example's worker
default and `--size` sets the process example's per-task work size. No example
needs a network, simulator, or service.

## Ordered tour

1. **`overview.py` — IMP-040 graph/executor overview.** `overview()` constructs
   the shared campaign graph (`lazy_root` then `construct(..., expand=True)`), resolves the
   `auto_resolve` frontier, finds `train`, resolves one node transiently, marks
   it with `enable_auto_resolve`, overrides its `epochs` parameter, resolves again,
   exports `inspection-plan.json`, and runs the graph. Returns the plan schema
   and nodes, override/auto-resolve facts, run status/result, log path, and
   record count. Artifact: `<out>/overview/inspection-plan.json` and
   `<out>/overview/runs/*.jsonl`.
2. **`inspection.py` — pre-run inspection.** `inspect_frontier()` shows the
   provisional `prepare` value from the resolve snapshot, `has_unresolved_nodes`, and `blocked_frontier` nodes including the
   waiting `evaluate`; `open_one_node()` opens only `train` instance 1;
   `auto_resolve_one()` marks only one occurrence; `re_inspect_override_reset()`
   overrides `expand.limit` from 2 to 3 and resets back to 2, checking the
   fan-out count each time.
3. **`planning.py` — `flow-plan/3` and refusals.**
   `export_inspection_and_values()` compares the value-free inspection export
   with `values=True`, before and after overriding `expand.limit`;
   `save_and_load_plan()` exports a plan to `<out>/planning/inspection-plan.json`,
   reloads it with `lazy_root(..., plan=path)` and `construct(..., plan=path)`, resolves it, and runs it;
   `plan_validation_refusal()` shows the schema refusal for `flow-plan/2`;
   `read_only_param_refusal()` shows the override refusal for a code-bound
   parameter.
4. **`graph_members.py` — `FlowGraph` and occurrence metadata.** `graph_members()` reads
   `nodes`, `find` by path and instance, `params`, `policy`, `auto_resolve`,
   `dependents`, `has_unresolved_nodes`, `blocked_frontier`, the resolve
   snapshot's `provisional`/`value` facts, and the in-memory `records` after a run.
5. **`gather_shapes.py` — `gather` shape variants.** `gather_shapes()` resolves
   list, tuple, namedtuple, dict, set, frozenset, bare future, and iterable
   values in one fan-in.
6. **`policies.py` — policy and failures.** `retry_example()` runs an explicit
   `@node(retries=2)` to its third attempt; `policy_override_example()` applies
   `override(..., policy=...)`; `timeout_example()` records `timeout` and raises
   `TimeoutError`; `failure_example()` records a skipped dependent with reason
   `dependency failed`.
7. **`run_log.py` — reading the executed truth.** `fixed_clock_logs()` runs the
   same flow twice with `fixed_clock=True` and checks byte-identical logs;
   `read_run_log()` shows `RunLog.records`, `filter`, and `summarize`;
   `summary_mode_log()` shows `summary=True` container counts;
   `disabled_log()` shows `log=None`.
8. **`process_nodes.py` — process-backed attempts.**
   `process_workers_example()` uses `FlowExecutor(process_workers=N)` and
   returns the burn results and `proc-*` worker names from the log. `cli.py`
   carries the `if __name__ == "__main__":` guard that process spawn needs.
9. **`shared_pool.py` — caller-owned pool.** `shared_pool_example()` passes one
   caller-owned `RecursivePool` to two executors through `pool=` and runs both graphs
   before the caller closes the pool; each run is submitted through the pool's
   `submit` API and no node is claimed or owned by binding.
10. **`cancel.py` — cooperative cancellation.** `cancel_run()` passes a
    caller-owned `threading.Event` to `run(..., cancel=stop)`; a gated node is
    cancelled, queued dependents are skipped with reason `cancelled`, and the
    run returns `status="cancelled"` with a complete log.
11. **`campaign.py` — file I/O campaign and fan-out.** `run_campaign()` writes
    cases, fans out retried simulations, evaluates each simulation, gathers one
    verdict, and returns the result plus the log summary and retry count.
    Artifact: `<out>/campaign/runs/*.jsonl` and case/simulation files under
    `<out>/campaign/`.

Shared graph definitions from IMP-045 and IMP-051 live in `definitions.py`
(`prepare`, `expand`, `train`, `evaluate`, `campaign`, `campaign_auto`).

## Representative CLI output

```text
== overview ==
{
  "auto_resolve": true,
  "epochs": 5,
  "schema": "flow-plan/3",
  "status": "ok",
  "transient_provisional": true
}
```

```text
== inspection_frontier ==
{
  "evaluate_blocked": true,
  "partial": true,
  "prepare_provisional": true,
  "prepare_value": {"case": "c0"}
}
```

```text
== process_workers ==
{
  "burn_attempts": 4,
  "status": "ok",
  "workers": ["proc-SpawnProcess-1", "proc-SpawnProcess-2", "proc-SpawnProcess-3", "proc-SpawnProcess-4"]
}
```

```text
== cancel ==
{
  "run_end_status": "cancelled",
  "skipped": ["cancelled", "cancelled"],
  "status": "cancelled"
}
```

Examples write only under the chosen output root; the default `_out` tree is
scratch and gitignored. No example ships committed generated artifacts.
