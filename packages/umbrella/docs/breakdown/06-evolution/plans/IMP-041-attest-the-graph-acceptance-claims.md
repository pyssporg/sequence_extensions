# IMP-041 — Attest the graph acceptance claims

## Intent

Serve `IMP-041`: put the graph package's own acceptance claims into its own suite, so a regression in overlap, the bound, the post-order walk, the error contract, or multi-pool submission fails `packages/futures/tests` instead of passing there.

## Scope

- New module `packages/futures/tests/test_contracts.py` with nine tests: three overlap/bound observations, two post-order walk observations, the dependency predicate, the wrapped `KeyboardInterrupt`, exception identity, and multi-pool submission without ownership errors.
- the (Evaluate a dependency graph) leaf: the evidence paragraph cites the new module, and the limits state the batch condition under which independent roots overlap.
- Not in scope: source changes, a new bound, the flow or GUI packages, the comparison-helper work owned by `IMP-040`.

## Steps

1. Write the test module against the shipped behaviour, using `threading.Barrier(2, timeout=5)` for overlap and no sleep, so the tests stay in the default gate. Owner: implementer; artifact: `packages/futures/tests/test_contracts.py`.
2. Run the graph suite and repeat the new module five times. Owner: implementer; artifact: command output.
3. Update the (Evaluate a dependency graph) leaf evidence and limits. Owner: implementer; artifact: `packages/futures/docs/breakdown/01-product/use-cases/pool/evaluate-a-dependency-graph.md`.
4. Validate the leaf with `bda`, the suite with the workspace pytest config, and the change with `ruff`. Owner: implementer; artifact: command output.

## Acceptance

- `pytest packages/futures/tests` reports 52 passed, nine of them the new module, and five repeated runs report 9 passed each.
- Each overlap test records a measured in-flight peak equal to the configured bound; an under-subscribed pool breaks the barrier and an over-subscribed one raises the measured peak, so both directions fail.
- the (Evaluate a dependency graph) leaf no longer concedes that no test measures overlap, and its limits state that independent roots overlap only when they are all in flight before the first result is read.
- Failure condition: any new test flakes in five runs, or the joined path measures a peak below the configured bound.

## Verification

- `pytest packages/futures/tests -q` — the count and the nine new tests.
- `for i in 1 2 3 4 5; do pytest packages/futures/tests/test_contracts.py -q; done` — no flake.
- `ruff check packages/futures/tests/test_contracts.py` and `bda check packages/futures/docs/breakdown/01-product/use-cases/pool/evaluate-a-dependency-graph.md --profile folder` — lint and leaf shape.

## Stop condition

Stop and re-plan as a scheduler defect if the diamond read from its join measures a peak below `max_workers`; do not weaken the assertion or restate the bound to fit the measurement.
