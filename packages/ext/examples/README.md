# ext examples — sequence helpers

Runnable tours for `sequence-extensions-ext`.
`packages/ext/tests/test_examples.py` executes them as part of `pytest`, so the
examples cannot drift from the library.

Run from the repository root:

```bash
python packages/ext/examples/sequences.py
```

## `sequences.py` — sequence helpers

A small run-report cleanup: filter the finished runs, map to scores, use a
sliding window, reduce, convert columns to a dict, and read one pair through
`KeyValueTuple`.

```bash
python packages/ext/examples/sequences.py
```

```text
metadata: solver : mock, cases : 4
finished: c1, c2, c3
scores:   0.82, 0.91, 0.74
mean:     0.823
best:     c2
moving:   0.865, 0.825
sum:      2.47
passing:  c1 : 0.82, c2 : 0.91
first:    c2 -> 0.91
report:   {'c1': 0.8, 'c2': 0.9, 'c3': 0.7}
inverse:  0.82 : c1, 0.91 : c2, 0.74 : c3
missing:  missing
stages:   [2, 4, 8, 16, 32]
```

Worth noticing:

- `map`, `filter`, and `window` return `list_ext`, so calls chain.
- `to_dict_key(cases)` turns the score column plus the case-name column into
  a `dict_ext`; `filter(func)` there receives `(key, value)`.
- `dict_ext.first(...)` returns a `KeyValueTuple`, so `.key` / `.value` read
  better than tuple indexing. `list_ext.first(...)` returns the item itself.
- `gen_ext.recursive_gen` is bounded here because `stop_f` is supplied; without
  it the walk is unbounded unless `iter_f` raises `StopIteration`.

## Contract and examples

The [ext reference](../docs/reference.md) owns the API contract: signatures,
parameters, return values, and raised errors. This folder owns the runnable
tour; `packages/ext/tests/` owns verification. There is no inline example
catalogue, so the documentation cannot drift from a copy that no test runs.
