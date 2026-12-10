# ext — sequence helpers

**Section home:** code under `src/sequence_extensions/ext/`; tests under `tests/`.

Functional helpers for Python's built-in sequences, independent of the graph and
flow layers. Code lives in [`src/sequence_extensions/ext/`](src/sequence_extensions/ext/);
the three classes and the tuple type are re-exported from the package root.

## Public names

- `list_ext` — an extended `list` with `map`, `filter`, `reduce`, `window`, …
- `dict_ext` — an extended `dict` with the same functional style.
- `gen_ext` — static helpers for generators and iterables (`to_list`, `recursive_gen`).
- `KeyValueTuple` — a `NamedTuple` with `.key` and `.value`.

## Where to look

- API contract — signatures, parameters, return values, and raised errors:
  [reference](docs/reference.md).
- Runnable tour: [`examples/sequences.py`](examples/sequences.py) and its
  [`examples/README.md`](examples/README.md).
- Tests: [`tests/`](tests/) — how each helper area is verified is
  owned by the [test strategy](/packages/umbrella/docs/breakdown/04-verification/testing.md).

## Boundaries

The layer is config-free and depends only on the standard library. It does not
import `graph` or `flow`, and nothing in the engine depends on a helper here;
the [repository README](/README.md) places it beside the other five.

## Breakdown

- [ext package breakdown](/packages/ext/docs/breakdown/README.md) — authoritative for this package's scope, interface, and verification.
- [Product breakdown](/packages/umbrella/docs/breakdown/README.md) — cross-package facts for the umbrella and the other distributions.
