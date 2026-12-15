# ext — package breakdown

The `ext` package gives callers higher-order helpers for Python's built-in sequences without a runtime dependency. This folder is the authoritative current-state account for the `sequence-extensions-ext` distribution; facts that cross packages belong to `/docs/architecture.md`.

## Scope

The package owns `list_ext`, `dict_ext`, `gen_ext`, and `KeyValueTuple`. It depends only on the standard library and declines every other concern.

## Public interface

It imports as `sequence_extensions.ext`; the same four public names are exported from the `sequence_extensions` root as `sequence_extensions.list_ext`, `sequence_extensions.dict_ext`, `sequence_extensions.gen_ext`, and `sequence_extensions.KeyValueTuple`.

| Public name | Module | Role |
| --- | --- | --- |
| `list_ext` | `list_ext.py` | Extended `list` with functional helpers |
| `dict_ext` | `dict_ext.py` | Extended `dict` with functional helpers |
| `gen_ext` | `gen_ext.py` | Static helpers for generators and iterables |
| `KeyValueTuple` | `dict_ext.py` | `NamedTuple` with `.key` and `.value` |

Per-method signatures, parameters, and return values stay in `/packages/ext/docs/reference.md`; runnable usage stays in `/packages/ext/examples/`. This breakdown does not duplicate them.

## Architecture and boundaries

Three source modules carry the package: `list_ext.py` defines `list_ext` over the built-in `list`, `dict_ext.py` defines `dict_ext` and `KeyValueTuple` over the built-in `dict`, and `gen_ext.py` defines the static `gen_ext` helpers; `__init__.py` re-exports the four public names. Helpers return the extended type, not a plain built-in (`list_ext.map`, `list_ext.filter`, and `list_ext.window` return `list_ext`; `dict_ext.filter`, `dict_ext.extend`, and `dict_ext.inverse` return `dict_ext`). The package uses the standard library and its own modules only and declares no dependency.

## Implementation, verification, operation

Source lives at `/packages/ext/src/sequence_extensions/ext/`. Distribution `sequence-extensions-ext` version `4.0.0` is declared in `/packages/ext/pyproject.toml` with `dependencies = []` and `requires-python = ">=3.11"`.

Tests in `/packages/ext/tests/` cover four modules — `test_list_ext.py`, `test_dict_ext.py`, `test_gen_ext.py`, and `test_examples.py` — run with `pytest packages/ext/tests`. The workspace marker policy applies `level_unit` to the verification section; the marker is declared in the root `pyproject.toml` and assigned by section in `/markers.py`. Modules exercise the names through the public imports (`sequence_extensions` root and `sequence_extensions.ext`).

Install with `pip install sequence-extensions-ext`; both import paths expose the same classes.

## How to read this folder

Enter through `INDEX.md`, whose generated `## Contents` lists the direct children with one-line summaries, then open the leaf that owns the concern. History is reached through `bdf archive` when configured; open work lives in the evolution folders.
