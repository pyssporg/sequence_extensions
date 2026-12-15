---
id: IMP-042
type: imp
title: Reframe graph as a futures library
summary: Rename the second distribution to futures, publish eleven names, and move the generic future mechanics down from flow
date: 2026-12-15
status: implemented
---

# Reframe graph as a futures library

## Purpose

The maintainer deciding where a futures helper lives uses this item to see the package identity, its surface, and its budget; without it, `ProcessFuture` stays an undocumented annexe of a package whose intent leaf says retry and timeout "stay outside".

---

The `futures` package presents itself as the futures library: the place that wraps the awkward parts of `concurrent.futures` and makes futures usable without re-deriving them. The dependency-graph future and its pool are one facet of it, not its whole reason.

Why now: `process_future` already shipped a per-attempt timeout, retries, and cancel/kill, while `why-graph-exists.md` still said "Declared retry, task timeout, and the run record stay outside", and `public-interface.md` called the module "a graph-package helper on purpose". One of the two had to move. Moving the identity was the honest repair: the code was right, the leaf was written before it.

Four parts, one change.

**1. Identity.** The distribution is `sequence-extensions-futures` and the import root is `sequence_extensions.futures` (renamed from `sequence-extensions-graph` and `sequence_extensions.graph`). Module filenames stay `graph_future.py` and `process_future.py`, so the change is one path segment, not a reshuffle of the public modules. The package is still the substrate the engine builds on, and it is also a product of its own; the sentence "This package is the substrate, not a product of its own" is withdrawn.

**2. Surface.** `ProcessFuture` is in the facade: eleven public names. `graph_future` carries all of them, so the umbrella re-exports `ProcessFuture` beside `GraphFuture` and `GraphPool`, and `process_future` remains a direct module path.

**3. Toolkit.** Six generic mechanics that `flow` hand-rolled moved down, because they are future mechanics with no policy, log, or run identity:

| Name | Home after the change | Contract |
| --- | --- | --- |
| `run_with_timeout` | `futures.mechanics` | run a callable in a daemon thread, join with a deadline, report result or error or timed-out without raising |
| `chain` | `futures.mechanics` | forward a future's result into another future, exactly once |
| `cancel_pending` | `futures.mechanics` | cancel not-done futures, swallowing the cancellation race |
| `collect` | `futures.mechanics` | rebuild a container shape from a list of futures, in order |
| `wait_all` | `futures.mechanics` | wait for every future, swallowing failures the caller already recorded |
| `settle_exception` | package public (`futures`) | settle a future once, unchanged |

`ProcessFuture` is the seventh: one bounded attempt in a child process.

Stays in `flow`: policy precedence, run identity and attempt-record assembly, the run log, the verdict, dependency-cause derivation, plan/override/reset/export, and process-child record replay. The attempt loop, backoff scheduling, timeout, process kill, and attempt callbacks live in `GraphFuture` and `ProcessFuture`.

**4. No size budget.** The 5,000-line rule (`DR-021`) is scrapped: a line count measured the wrong thing, and a library that exists to absorb duplicated mechanics grows as it does so. The guardrail test is deleted rather than repaired. What remains is structural, not numeric: zero runtime dependencies, standard library only, no sibling imports, and adoption bounded by what is genuinely generic.

Consequences and risks:

- The old `sequence_extensions.graph` module path is gone. Accepted by the owner; there is no shim, because a shim keeps the old name alive and the reframe exists to remove it.
- The pins in `packages/flow/pyproject.toml` and `packages/umbrella/pyproject.toml` name `sequence-extensions-futures`.
- Documentation naming `graph` as the substrate is rewritten to the new identity, not string-substituted: the sentences that assert "substrate, not a product" or "retry stays outside" became false.
- Generated registers (`INDEX.md`, the archive register, `*.egg-info`) are refreshed by the tool that owns them, never hand-edited.

Non-goals: no seventh distribution; no flow policy moved down; `ext`, `runner`, and `gui` are untouched except for the rename.

Verification: the full workspace suite is green, `ruff check packages tests` passes, an eleven-name contract test exists, and `flow` calls the library instead of keeping its own copies.
