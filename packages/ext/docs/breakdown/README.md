# ext — package breakdown

## Purpose

The `ext` package gives callers higher-order helpers for Python's built-in
sequences without a runtime dependency.

---

## Scope

This file is the authoritative current-state account for the
`sequence-extensions-ext` distribution; it owns this package's scope,
interface, boundaries, implementation, verification, and operation. Facts that
cross packages belong to the [architecture document](/docs/architecture.md).

The package owns `list_ext`, `dict_ext`, `gen_ext`, and `KeyValueTuple`. It
depends only on the standard library and declines every other concern.

## Public interface

The package imports as `sequence_extensions.ext`; the same four public names are
exported from the `sequence_extensions` import root as
`sequence_extensions.list_ext`,
`sequence_extensions.dict_ext`, `sequence_extensions.gen_ext`, and
`sequence_extensions.KeyValueTuple`.

| Public name | Module | Role |
| --- | --- | --- |
| `list_ext` | `list_ext.py` | Extended `list` with functional helpers |
| `dict_ext` | `dict_ext.py` | Extended `dict` with functional helpers |
| `gen_ext` | `gen_ext.py` | Static helpers for generators and iterables |
| `KeyValueTuple` | `dict_ext.py` | `NamedTuple` with `.key` and `.value` |

Per-method signatures, parameters, and return values are owned by
[`reference.md`](/packages/ext/docs/reference.md); runnable usage is owned by
[`examples/`](/packages/ext/examples/README.md). This breakdown does not
duplicate them.

## Architecture and boundaries

Three source modules carry the package: `list_ext.py` defines `list_ext` over
the built-in `list`, `dict_ext.py` defines `dict_ext` and `KeyValueTuple` over
the built-in `dict`, and `gen_ext.py` defines the static `gen_ext` helpers.
`__init__.py` re-exports the four public names.

- Helpers return the extended type, not a plain built-in: `list_ext.map`,
  `list_ext.filter`, and `list_ext.window` return `list_ext`;
  `dict_ext.filter`, `dict_ext.extend`, and `dict_ext.inverse` return
  `dict_ext`.
- The package uses the standard library and its own modules only, and declares
  no dependency.

## Implementation

The source lives at `/packages/ext/src/sequence_extensions/ext/`. The
distribution is `sequence-extensions-ext`, version `4.0.0`, declared in
`/packages/ext/pyproject.toml` with `dependencies = []` and
`requires-python = ">=3.11"`.

## Verification

Tests live at `/packages/ext/tests/` in four modules: `test_list_ext.py`,
`test_dict_ext.py`, `test_gen_ext.py`, and `test_examples.py`. Run them with:

```bash
pytest packages/ext/tests
```

The workspace marker policy applies `level_unit` to this section; the marker is
declared in the root `pyproject.toml` and assigned by section in
`/markers.py`. The modules exercise the names through the public imports
(`sequence_extensions` root and `sequence_extensions.ext`).

## Operation

Install the package on its own:

```bash
pip install sequence-extensions-ext
```

The four public names import from `sequence_extensions` or
`sequence_extensions.ext`; both paths expose the same classes.

## Layers

- [Intent](00-intent/README.md) — why the package exists and what it refuses.
- [Product](01-product/README.md) — the capabilities a caller relies on.
- [`INDEX.md`](INDEX.md) — generated navigation for this folder.
