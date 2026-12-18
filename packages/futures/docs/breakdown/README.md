# futures — package breakdown

This folder is the authoritative current-state record for the `futures` distribution: the awkward parts of `concurrent.futures` made usable, so a reader can decide what the library guarantees and where its interface ends.

`RecursiveFuture` nodes form a DAG and `RecursivePool` executes them on a bounded
thread pool; a node built with `process=True` runs each attempt in a child process.
The library supports dependency-ordered evaluation, exact node results,
recursive pool-side resolution of returned work, bounded result inspection,
failure handling and dependent cancellation, graph-shape viewing as text or
plain data, lifecycle observation, attempt bounds, named input override and
reset, and selective re-evaluation of only the changed step and its dependents.
The library is the engine's
substrate and a product of its own, with zero runtime dependencies and no
sibling import or declaration; the layer order and the one-way rule live in the
repository architecture document. The package is imported as
`sequence_extensions.futures`; its package root re-exports seven names,
including `CycleError`, `Edge`, `GraphShape`, and `snapshot`, while the
`sequence_extensions` root re-exports `RecursiveFuture`, `RecursivePool`, and
`AttemptPolicy`; the `node`, `policy`, `pool`, `mechanics`, and `shape` module
paths stay importable directly; the graph helpers stay on `RecursiveFuture` as
static methods, and the settlement helpers live on the `mechanics` module path.
The distribution is `sequence-extensions-futures`, version 4.0.0,
with `dependencies = []` and Python `>=3.11` (`packages/futures/pyproject.toml:6`);
source lives under `packages/futures/src/sequence_extensions/futures/`, and the
suite under `packages/futures/tests/` runs with `pytest packages/futures/tests`.
Per-method signatures, parameters, returns, and raises are owned by the futures
reference document (`../reference.md`); runnable usage is the examples under
`packages/futures/examples/`, with `packages/futures/examples/cli.py` as runner.

## How to read this folder

Enter through `INDEX.md` — its generated `## Contents` lists the direct layer
folders with one-line summaries — then open the folder and leaf that owns the
concern.
