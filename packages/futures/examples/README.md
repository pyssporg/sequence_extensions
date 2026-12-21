# futures examples — the futures library

Runnable tours for `sequence-extensions-futures`.

```bash
.venv/bin/python packages/futures/examples/cli.py
.venv/bin/python packages/futures/examples/cli.py graph_futures
.venv/bin/python packages/futures/examples/cli.py attempts
.venv/bin/python packages/futures/examples/cli.py containers
.venv/bin/python packages/futures/examples/cli.py containers --verbose
.venv/bin/python packages/futures/examples/cli.py --out /tmp/futures-examples.json
.venv/bin/python packages/futures/examples/record_outputs.py
.venv/bin/python packages/futures/examples/record_outputs.py --check
```

- `graph_futures.py` — `RecursiveFuture` / `RecursivePool` diamonds, returned
  work, plain-future dependencies, failure propagation, and wait timeouts.
- `attempts.py` — retry/backoff/attempt callbacks, per-attempt timeouts,
  `guard`, step cancellation, and process-mode retries.
- `containers.py` — lists and dicts: fan out from list/dict inputs, collect
  results back into a container, pass containers as arguments, why futures
  inside a container stay plain values, unpack a returned list of futures with
  `unpack`, and overriding/resetting container arguments.
- `cli.py` — selects example modules, prints inner-workings with `-v/--verbose`,
  and can write results as JSON.
- `record_outputs.py` — runs every example with `verbose=True`, captures its
  return value and printed lines, and rewrites the generated comment block under
  each example function; `--check` fails when a block is stale.

Every example supports an optional keyword-only `verbose=True` that prints its
inner-workings to stdout; the recorded comment blocks are the stored output of
those runs.

The old `mechanics` example module is removed with the public `mechanics`
surface.
