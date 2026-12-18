# futures examples — the futures library

Runnable tours for `sequence-extensions-futures`.
Each example module now holds small, single-purpose functions that return plain
values instead of printing. `cli.py` owns argument parsing, printing,
temporary marker directories, and the only `__main__` guard. The functions take
inputs such as process marker paths explicitly, so
`packages/futures/tests/test_examples.py` exercises both the functions and the
CLI as part of `pytest`.

Run from the repository root:

```bash
.venv/bin/python packages/futures/examples/cli.py
```

The optional selector runs one module (`all`, `graph_futures`, `attempts`,
or `mechanics`); `--out FILE` also writes the results as JSON:

```bash
.venv/bin/python packages/futures/examples/cli.py graph_futures
.venv/bin/python packages/futures/examples/cli.py --out /tmp/futures-examples.json
```

Example selector output:

```text
[graph_futures]
diamond: 50
chained: 20
plain_future: 20
error: ZeroDivisionError
timeout: TimeoutError
```

## `graph_futures.py` — the dependency-graph facet

Small functions: `diamond_graph()`, `chained_future()`,
`plain_future_dependency()`, `node_error()`, and `wait_timeout()`; `outer()` is
the returned-future helper and `add`/`scale` are node functions.

- `GraphFuture(fn, dependency, ...)` replaces dependency arguments with their
  results before `fn` runs; under a pool those values are the pool-resolved
  outcomes, including recursively returned work. `diamond_graph()` runs `base`
  once, then `left` and `right` in parallel, and returns `total`.
- `chained_future()` shows a node body returning another `GraphFuture`;
  `pool.result` resolves the returned work to the inner value without holding a
  worker, while the outer node's own result stays the returned `GraphFuture`.
- `plain_future_dependency()` shows any `concurrent.futures.Future` as a
  dependency too, so a graph can join a future produced outside the graph
  layer; under a pool a plain-future chain is also resolved recursively to its
  final value.
- `node_error()` shows a node exception propagating from `pool.result()`;
  `wait_timeout()` bounds only the wait, not the node body.
- `with GraphPool(...)` is the cleanup form: pending work scheduled on the pool
  is cancelled on exit and the executor is shut down; nodes are not claimed or
  owned.

## `attempts.py` — attempt policy and cancellation

Small functions: `retry_with_on_attempt()`, `timeout_retry()`,
`guard_rejects_wait()`, `cancel_pending_node()`, `cancel_running_node()`, and
`process_retry(counter_path)`. `_process_flaky` stays module-level and picklable
for process mode.

- `retry_with_on_attempt()` shows `retries`, `retry_delay`, and
  `on_attempt(attempt, status, error, duration)`, reporting error, error, ok.
- `timeout_retry()` shows that `timeout` is per attempt: the first attempt
  times out and the second gets a fresh budget.
- `guard_rejects_wait()` shows `guard(future)` rejecting one wait before
  `result()` blocks; once the node is done the guard is not called.
- `cancel_pending_node()` starts a node with `pool.submit(node)` and cancels it
  before dispatch, so its body never runs. `cancel_running_node()` starts work
  with `pool.submit(...)` and cancels a running thread-mode node: it reports
  `cancelled`, stops retries, discards the late result, and cancels its
  dependent through the dependency cascade while upstream nodes stay untouched.
- `process_retry(counter_path)` runs each attempt in a child process (`process=True`) after
  dependencies resolve, so the function and arguments are spawn-picklable.
- The attempt options are reserved keyword-only names: `timeout` bounds one
  attempt, `retries` adds attempts after the first, and `retry_delay` waits
  between them (the wait wakes on `cancel()`). `status` is `ok`, `error`,
  `timeout`, or `cancelled`; `error` is the failure or `None`; an exception
  raised by the callback is swallowed.

## `mechanics.py` — generic future mechanics

Small functions, one per helper in `sequence_extensions.futures.mechanics`:
`run_with_timeout_states()`, `errors_as_values_results()`,
`settle_result_once()`, `forward_settlement_outcomes()`, `cancel_pending_count()`,
`resolve_containers_structure()`, and `wait_all_ignoring_errors_settles()`.

- `run_with_timeout` reports a `TimedRun` with `state` `ok`, `error`, or
  `timed_out` and never raises; a timed-out daemon thread is not preempted, so
  it may still land side effects after the verdict. A node with `process=True`
  is the path when a deadline must actually stop work.
- `errors_as_values` turns a raised `Exception` into a returned `ErrorValue`
  (frozen and picklable) or the result of `on_error`; a non-`Exception`
  `BaseException` such as `SystemExit` still propagates. Both names are
  module-level only, not in the facade `__all__`.
- `settle_result` sets a value at most once and reports whether it landed; a
  done or cancelled future is left untouched and the cancellation race is
  swallowed. It is the value-side twin of `settle_exception`.
- `forward_settlement(source, target)` forwards a result, a raised exception (normalised),
  or a cancellation exactly once and returns `target`; a target already settled
  keeps its settlement.
- `cancel_pending` cancels only not-done futures, returns how many were
  cancelled, and skips a future that settles during the attempt.
- `resolve_containers` rebuilds the container shape (mapping to plain `dict`, list/tuple/
  set/frozenset kept, namedtuples rebuilt) and calls `resolve` once per
  non-container leaf; values are walked and keys are not. The default resolver
  only resolves `concurrent.futures.Future` — a `GraphFuture` is left as a leaf.
- `wait_all_ignoring_errors` waits for every future and swallows failures and cancellations on
  purpose; the caller is expected to hold each outcome elsewhere.

## Contract and examples

The [futures reference](../docs/reference.md) owns the API contract: signatures,
parameters, return values, and raised errors. This folder owns the runnable
tour; `packages/futures/tests/` owns verification. There is no inline example
catalogue, so the documentation cannot drift from a copy that no test runs.
