# futures examples — the futures library

Runnable tours for `sequence-extensions-futures`.
`packages/futures/tests/test_examples.py` executes them as part of `pytest`, so
the examples cannot drift from the library.

Run from the repository root:

```bash
python packages/futures/examples/graph_futures.py
```

## `graph_futures.py` — the dependency-graph facet

Build a diamond (`base` → `left` / `right` → `total`), chain a node that
returns another future, and handle the two failure modes of a future pool.

```bash
python packages/futures/examples/graph_futures.py
```

```text
diamond:  50
chained:  20
plain:    20
node error: ZeroDivisionError
timeout:    TimeoutError
```

Worth noticing:

- `GraphFuture(fn, dependency, ...)` replaces dependency arguments with their
  results before `fn` runs. `base` runs once, `left` and `right` in parallel.
- A node function may return another `GraphFuture`; its result is forwarded
  without holding a worker.
- Any `concurrent.futures.Future` is a dependency too, so a graph can join a
  future produced outside the graph layer.
- A node's exception propagates from `pool.result()`; `wait_timeout=` bounds the
  wait, not the node body.
- `with GraphPool(...)` is the cleanup form: pending nodes are cancelled on
  exit and the executor is shut down.

## `attempts.py` — attempt policy and cancellation

Show retries with `retry_delay` and `on_attempt`, a per-attempt timeout,
`guard` rejecting a wait, `GraphFuture.cancel()` for a pending node and for a
running node with a dependent, and a brief process-mode retry.

```bash
python packages/futures/examples/attempts.py
```

```text
retried:          3
retry statuses:   [(1, 'error'), (2, 'error'), (3, 'ok')]
timeout retry:    ok
timeout statuses: [(1, 'timeout', 'TimeoutError'), (2, 'ok', None)]
guard:            guard refused wait -> released
pending cancel:   True ran: False
running cancel:   True True True CancelledError
cancel statuses:  [(1, 'cancelled')]
process retry:    2 [(1, 'error'), (2, 'ok')]
```

Worth noticing:

- The attempt options are reserved keyword-only names: `timeout` bounds one
  attempt, `retries` adds attempts after the first, and `retry_delay` waits
  between them (the wait wakes on `cancel()`). A timeout is per attempt, so the
  next attempt gets a fresh budget.
- `on_attempt(attempt, status, error, duration)` is called once per attempt in
  both thread and process mode. `status` is `ok`, `error`, `timeout`, or
  `cancelled`; `error` is the failure or `None`; an exception raised by the
  callback is swallowed.
- In thread mode a timed-out body cannot be stopped; its late result is
  discarded while the worker stays occupied until the body returns. In process
  mode the child is killed — see `process_future.py` for the direct API.
- `guard(future)` runs before `result()` blocks on a not-yet-done node and may
  raise to reject the wait; once the node is done it is not called.
- Cancelling a pending node before dispatch means its body never runs.
  Cancelling a running thread-mode node sets its cancel flag, reports
  `cancelled`, stops further retries, and discards the late result; dependents
  cancel through the dependency cascade, while upstream nodes are untouched.
  `cancel()` returns `False` once the node is done.
- Process mode runs each attempt through `ProcessFuture` after dependencies
  resolve, so the function and arguments must be spawn-picklable and a
  returned future settles a `TypeError`.

## `process_future.py` — process-backed future

Run a callable across a process boundary, kill a sleeping child with a policy
timeout, retry with `on_attempt` and an attempt count, and stop a child with
`cancel()` and `kill()`.

```bash
python packages/futures/examples/process_future.py
```

```text
doubled:          42
timeout:          attempt 1 exceeded 0.5 s; child killed
timeout attempts: 1
timeout marker:   False
timeout statuses: [(1, 'timeout', 'TimeoutError')]
retried:          3 attempts: 3
retry statuses:   [(1, 'error'), (2, 'error'), (3, 'ok')]
cancel:           True CancelledError marker: False
kill:             CancelledError marker: False cancelled: True
children left:    0
```

Worth noticing:

- `ProcessFuture` is a real `concurrent.futures.Future` subclass: `result()`,
  `exception()`, `add_done_callback()`, `wait()`, and `as_completed()` work,
  and done-callbacks run on the supervisor thread.
- Each attempt runs in a fresh `spawn` child, so the callable, its arguments,
  its result, and any raised exception must be picklable. A value that cannot
  cross the boundary raises `pickle.PicklingError`; an unpicklable callable or
  argument is terminal and is not retried.
- `timeout` is per attempt: the child is terminated (then killed if it lingers)
  and the future raises `TimeoutError("attempt N exceeded T s; child killed")`.
  `result(timeout=...)` only bounds the caller's wait and does not kill.
- `retries` adds one fresh child per attempt; the last failure is what
  `result()` raises, `attempts` counts attempts started, and `on_attempt`
  reports `ok`, `error`, `timeout`, or `cancelled` with the failure and
  monotonic duration.
- `cancel()` returns whether the future was cancelled (`False` once done);
  `kill()` stops the current child and ends the future cancelled. Both leave
  the future in the cancelled state, and live children are killed at
  interpreter exit.

## `mechanics.py` — generic future mechanics

One demonstration per helper in `sequence_extensions.futures.mechanics`:
`TimedRun` / `run_with_timeout`, `ErrorValue` / `errors_as_values`,
`settle_result`, `chain`, `cancel_pending`, `collect`, and `wait_all`.

```bash
python packages/futures/examples/mechanics.py
```

```text
run_with_timeout: ('ok', 42) ('error', 'ValueError') timed_out
errors_as_values: ErrorValue(type='ValueError', message='bad 7') 42
settle_result:    (True, False, 5)
chain:            (7, 'ValueError') True
cancel_pending:   (2, 1, [True, True])
collect:          {'first': 1, 'pair': (2, [3, {'leaf': 4}]), 'plain': 'literal'}
wait_all:         (None, 'late', True, True)
```

Worth noticing:

- `run_with_timeout` reports a `TimedRun` with `state` `ok`, `error`, or
  `timed_out` and never raises; a timed-out daemon thread is not preempted, so
  it may still land side effects after the verdict. `ProcessFuture` is the path
  when a deadline must actually stop work.
- `errors_as_values` turns a raised `Exception` into a returned `ErrorValue`
  (frozen and picklable) or the result of `on_error`; a non-`Exception`
  `BaseException` such as `SystemExit` still propagates. Both names are
  module-level only, not in the facade `__all__`.
- `settle_result` sets a value at most once and reports whether it landed; a
  done or cancelled future is left untouched and the cancellation race is
  swallowed. It is the value-side twin of `settle_exception`.
- `chain(source, target)` forwards a result, a raised exception (normalised),
  or a cancellation exactly once and returns `target`; a target already settled
  keeps its settlement.
- `cancel_pending` cancels only not-done futures, returns how many were
  cancelled, and skips a future that settles during the attempt.
- `collect` rebuilds the container shape (mapping to plain `dict`, list/tuple/
  set/frozenset kept, namedtuples rebuilt) and calls `resolve` once per
  non-container leaf; values are walked and keys are not. The default resolver
  only resolves `concurrent.futures.Future` — a `GraphFuture` is left as a leaf.
- `wait_all` waits for every future and swallows failures and cancellations on
  purpose; the caller is expected to hold each outcome elsewhere.

## Contract and examples

The [futures reference](../docs/reference.md) owns the API contract: signatures,
parameters, return values, and raised errors. This folder owns the runnable
tour; `packages/futures/tests/` owns verification. There is no inline example
catalogue, so the documentation cannot drift from a copy that no test runs.
