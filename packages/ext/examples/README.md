# ext examples — sequence helpers

Small, runnable examples for `sequence-extensions-ext`.
Each example module holds short functions that take explicit inputs and return
plain values. `cli.py` owns the sample data and prints the result.

`packages/ext/tests/test_examples.py` calls the example functions and the CLI
entry point as part of `pytest`, so the examples cannot drift from the library.

Run from the repository root:

```bash
.venv/bin/python packages/ext/examples/cli.py
```

## Layout

- `list_examples.py` — minimal `list_ext` functions: `finished_runs`,
  `case_names`, `score_values`, `mean_score`, `best_case`, `moving_averages`,
  `total_score`, `safe_item`, and `join_values`.
- `dict_examples.py` — minimal `dict_ext` functions: `keyed_scores`,
  `passing_scores`, `best_record`, `rounded_records`, `inverse_records`, and
  `format_mapping`.
- `gen_examples.py` — minimal `gen_ext` function: `doubling_stages`.
- `cli.py` — optional argument selector (`all`, `list`, `dict`, `gen`) and
  printed demo output.

## CLI — sequence-helper tour

The default run takes no arguments and executes every example group:

```bash
.venv/bin/python packages/ext/examples/cli.py
```

```text
finished: c1, c2, c3
scores:   0.82, 0.91, 0.74
mean:     0.823
best:     c2
moving:   0.865, 0.825
sum:      2.47
missing:  missing
metadata: solver : mock, cases : 4
passing:  c1 : 0.82, c2 : 0.91
first:    c2 -> 0.91
report:   {'c1': 0.8, 'c2': 0.9, 'c3': 0.7}
inverse:  0.82 : c1, 0.91 : c2, 0.74 : c3
stages:   [2, 4, 8, 16, 32]
```

Run one group with a selector, for example:

```bash
.venv/bin/python packages/ext/examples/cli.py list
```

Worth noticing:

- `finished_runs`, `case_names`, and `score_values` return plain lists; the
  chained `filter`/`map` work stays inside each function.
- `keyed_scores(cases, scores)` turns parallel columns into a `dict_ext`;
  `passing_scores` filters it by value.
- `best_record` returns a `KeyValueTuple`, so `.key` / `.value` read better than
  tuple indexing.
- `doubling_stages` bounds `gen_ext.iterate` with `continue_when`; without it the
  walk is unbounded unless `next_func` raises `StopIteration`.

## Contract and examples

The [ext reference](../docs/reference.md) owns the API contract: signatures,
parameters, return values, and raised errors. This folder owns the runnable
tour; `packages/ext/tests/` owns verification. There is no inline example
catalogue, so the documentation cannot drift from a copy that no test runs.
