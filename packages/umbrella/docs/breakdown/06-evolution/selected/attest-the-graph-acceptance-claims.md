---
id: IMP-041
type: imp
title: Attest the graph acceptance claims
summary: Graph-level overlap and bound, the two helper functions, the wrapped-interrupt and identity contracts, and cross-pool rejection, each with a test
date: 2026-12-14
status: selected
---

# Attest the graph acceptance claims

## Purpose

The maintainer deciding whether the graph acceptance claims are attested uses this item to bound the missing graph-level evidence; without it, overlap rests on a flow-level test and four public contracts have no coverage in the suite that owns them.

---

The graph product asserted five behaviours its own suite did not observe at selection time. The (Evaluate a dependency graph) leaf states that independent steps overlap and concurrency never exceeds the bound (`packages/futures/docs/breakdown/01-product/use-cases/evaluate-a-dependency-graph.md:29`); as refreshed, its evidence cites `packages/futures/tests/test_contracts.py` at `:39-44`; the overlap tests are at `packages/futures/tests/test_contracts.py:64`, `:100`, and `:123`. The (Graph public interface) leaf publishes `iter_postorder` and `is_dependency`, claims a body's `KeyboardInterrupt` arrives wrapped in `RuntimeError`, and states that a node bound to another pool raises `ValueError`; those contracts are attested in `packages/futures/tests/test_contracts.py:282` (with `:293` and `:329`); `packages/flow/tests/test_hardening.py` is 195 lines and no longer hosts that observation.

All five behaviours were measured by probe during the review; none is known to be wrong. The gap is custody: the package that owns the promise does not hold the observation, so a regression there passes its own suite. The test module `packages/futures/tests/test_contracts.py:1` now exists and holds the observations, and the leaf cites it at `:39-44`.

| Claim | Observation that closes it |
| --- | --- |
| Steps overlap within the bound | Peak in-flight equals the bound on a joined diamond |
| Independent roots overlap | Two roots bound before the first read peak at two |
| The walk is deterministic | Two walks of one diamond agree; shared node once |
| The walk rejects a cycle | Fabricated back-edge raises `ValueError` naming it |
| `KeyboardInterrupt` cannot hang | The read raises `RuntimeError` naming it |
| The exception object survives | The caught object is the one the body raised |
| One node belongs to one pool | Second bind raises; the first still returns |

The change is one test module, `packages/futures/tests/test_contracts.py:1`, plus two edits to the (Evaluate a dependency graph) leaf: its evidence paragraph cites the module, and its limits state the batch condition. The public surface, the scheduler, and `flow` do not change, and no new bound is created.

Acceptance: `pytest packages/futures/tests` reports 52 passed, nine of them new; the overlap tests use a barrier and record a measured peak, so they stay in the default gate; repeated runs do not flake; and the (Evaluate a dependency graph) leaf names the observation and the condition a caller can act on. The plan is `IMP-041-attest-the-graph-acceptance-claims.md` beside this item.

Done when the observations sit in the ordinary gate and the product leaf states the limit, not when the probe disappears.

Reversal condition: if the joined path measures a peak below the configured bound, the gap is a scheduler defect, not missing evidence. Re-scope this item to that defect and keep the test that exposed it.
