---
id: IMP-042
type: imp
title: Reframe graph as a futures library
summary: Rename the second distribution to futures, publish eleven names, move six generic future mechanics down from flow, and measure the engine core on flow alone
date: 2026-12-15
status: selected
---

# Reframe graph as a futures library

## Purpose

The maintainer deciding where a futures helper lives uses this item to see the package identity, its surface, and its budget; without it, `ProcessFuture` stays an undocumented annexe of a package whose intent leaf says retry and timeout "stay outside".

---

The `graph` package stops presenting itself as "the dependency-graph substrate" and becomes the futures library: the place that wraps the awkward parts of `concurrent.futures` and makes futures usable without re-deriving them. The dependency-graph future and its pool become one facet of it, not its whole reason.

Why now: `process_future` already ships a per-attempt timeout, retries, and cancel/kill, while `why-graph-exists.md` still says "Declared retry, task timeout, and the run record stay outside", and `public-interface.md` calls the module "a graph-package helper on purpose". One of the two has to move. Moving the identity is the honest repair: the code is right, the leaf was written before it.

Four parts, one change.

**1. Identity.** `graph` becomes `futures`: distribution `sequence-extensions-graph` becomes `sequence-extensions-futures`, import root `sequence_extensions.graph` becomes `sequence_extensions.futures`. Module filenames stay `graph_future.py` and `process_future.py`, so the change is one path segment, not a reshuffle of the public modules. The package is still the substrate the engine builds on, but it is now also a product of its own; the sentence "This package is the substrate, not a product of its own" is withdrawn.

**2. Surface.** `ProcessFuture` joins the facade: eleven public names. `graph_future` carries all of them, so the umbrella re-exports `ProcessFuture` beside `GraphFuture` and `GraphPool`, and `process_future` remains a direct module path.

**3. Toolkit.** Six generic mechanics that `flow` hand-rolls today move down, because they are future mechanics with no policy, log, or run identity:

| Name | Today | Contract |
| --- | --- | --- |
| `run_with_timeout` | `flow/_execution/_timeout.py:25` | run a callable in a daemon thread, join with a deadline, report result or error or timed-out without raising |
| `chain` | `flow/_execution/attempt.py:256` core | forward a future's result into another future, exactly once |
| `cancel_pending` | `GraphPool.close` core | cancel not-done futures, swallowing the cancellation race |
| `collect` | `flow/_execution/gather.py:136` | rebuild a container shape from a list of futures, in order |
| `wait_all` | `flow/_execution/settle.py:28` core | wait for every future, swallowing failures the caller already recorded |
| `settle_exception` | already public | settle a future once, unchanged |

`ProcessFuture` is the seventh: one bounded attempt in a child process.

Stays in `flow`: the attempt loop, backoff scheduling, the run log, the verdict, `drain`'s audit barrier, `dependency_failure`'s cause walk, and the ruling that a timed-out attempt is abandoned. They look mechanical and are not.

**4. Budget.** `graph` leaves the engine core, so the 5,000-line budget (`DR-021`) measures `flow` alone (4,497 lines today). The guardrail test counts nothing and passes vacuously (`packages/umbrella/tests/test_contracts.py:34-39`); it is repaired to count real `flow` source files. The futures library keeps its own discipline: zero runtime dependencies, standard library only, no sibling imports.

Consequences and risks:

- The module path breaks inside 3.x: `sequence_extensions.graph` disappears. Accepted by the owner; there is no shim, because a shim keeps the old name alive and the reframe exists to remove it.
- Two pins move: `packages/flow/pyproject.toml` and `packages/umbrella/pyproject.toml`.
- Documentation naming `graph` as the substrate is rewritten to the new identity, not string-substituted: the sentences that assert "substrate, not a product" or "retry stays outside" become false.
- Generated registers (`INDEX.md`, the archive register, `*.egg-info`) are refreshed by the tool that owns them, never hand-edited.

Non-goals: no seventh distribution; no flow policy moved down; `ext`, `runner`, and `gui` are untouched except for the rename.

Verification: the full workspace suite green, `ruff check packages tests`, an eleven-name contract test, and a guardrail that fails when `flow` exceeds 5,000 lines.
