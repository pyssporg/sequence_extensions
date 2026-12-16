# ext — sequence helpers

**Section home:** code under `src/sequence_extensions/ext/`; tests under `tests/`.

Functional helpers for Python's built-in sequences, with no runtime dependency.
Code lives in [`src/sequence_extensions/ext/`](src/sequence_extensions/ext/);
the three classes and the tuple type are re-exported from the package root.

## Public names

- `list_ext` — an extended `list` with `map`, `filter`, `reduce`, `window`, …
- `dict_ext` — an extended `dict` with the same functional style.
- `gen_ext` — static helpers for generators and iterables (`to_list`, `recursive_gen`).
- `KeyValueTuple` — a `NamedTuple` with `.key` and `.value`.

## Where to look

- API contract — signatures, parameters, return values, and raised errors:
  [reference](docs/reference.md).
- Runnable tour: [`examples/cli.py`](examples/cli.py), the single-purpose
  modules [`examples/list_examples.py`](examples/list_examples.py),
  [`examples/dict_examples.py`](examples/dict_examples.py), and
  [`examples/gen_examples.py`](examples/gen_examples.py), plus their
  [`examples/README.md`](examples/README.md). Run the tour from the repository
  root with `.venv/bin/python packages/ext/examples/cli.py`.
- Tests: [`tests/`](tests/).

## Boundaries

The package is config-free and depends only on the standard library; it declares
no sibling distribution and takes on no concern outside sequence work. The layer
order and the one-way dependency rule are owned by
[architecture](/docs/architecture.md).

## Breakdown

- [ext package breakdown](/packages/ext/docs/breakdown/README.md) — authoritative for this package's scope, interface, and verification.
