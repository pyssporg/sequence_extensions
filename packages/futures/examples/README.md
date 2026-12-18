# futures examples — the futures library

Runnable tours for `sequence-extensions-futures`.

```bash
.venv/bin/python packages/futures/examples/cli.py
.venv/bin/python packages/futures/examples/cli.py graph_futures
.venv/bin/python packages/futures/examples/cli.py attempts
.venv/bin/python packages/futures/examples/cli.py --out /tmp/futures-examples.json
```

- `graph_futures.py` — `RecursiveFuture` / `RecursivePool` diamonds, returned
  work, plain-future dependencies, failure propagation, and wait timeouts.
- `attempts.py` — retry/backoff/attempt callbacks, per-attempt timeouts,
  `guard`, step cancellation, and process-mode retries.
- `cli.py` — selects example modules and can write results as JSON.

The old `mechanics` example module is removed with the public `mechanics`
surface.
