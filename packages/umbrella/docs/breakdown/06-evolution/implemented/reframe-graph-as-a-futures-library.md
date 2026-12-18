---
id: IMP-042
type: imp
title: Reframe graph as a futures library
summary: Rename the second distribution to futures and move generic future mechanics down from flow; the later overhaul settles it on three public Recursive* surfaces with RecursivePool
date: 2026-12-15
status: implemented
---

# Reframe graph as a futures library

## Purpose

The maintainer deciding where a futures helper lives uses this item to see the package identity, its surface, and its budget; without it, `ProcessFuture` stays an undocumented annexe of a package whose intent leaf says retry and timeout "stay outside".

---

The `futures` package presents itself as the futures library: the place that wraps the awkward parts of `concurrent.futures` and makes futures usable without re-deriving them. The dependency-graph future and its pool are one facet of it, not its whole reason. Why now: `process_future` already shipped a per-attempt timeout, retries, and cancel/kill, while `why-graph-exists.md` still said "Declared retry, task timeout, and the run record stay outside", and `public-interface.md` called the module "a graph-package helper on purpose". One of the two had to move. Moving the identity was the honest repair: the code was right, the leaf was written before it.

**1. Identity.** The distribution is `sequence-extensions-futures` and the import root is `sequence_extensions.futures` (renamed from `sequence-extensions-graph` and `sequence_extensions.graph`). The package is the substrate the engine builds on, and it is also a product of its own; the sentence "This package is the substrate, not a product of its own" is withdrawn.

**2. Surface.** The reframe first published an intermediate `GraphFuture`/`GraphPool` design with eleven names, including `ProcessFuture`. The later architecture overhaul replaced that design with three public `Recursive*` surfaces: `RecursiveFuture` (`recursive_future.py`) owns one step, `RecursiveGraph` (`recursive_graph.py`) owns read-only relationships, traversal, shape, validation, and failure origin, and `RecursivePool` (`recursive_pool.py`) owns bounded evaluation and returned-work resolution. Unprefixed helper types and errors sit beside the three surfaces; the umbrella re-exports `RecursiveFuture`, `RecursivePool`, and `AttemptPolicy` (`packages/futures/docs/architecture-overhaul-tracker.md:11-19`).

**3. Toolkit.** The reframe moved generic mechanics down because they are future mechanics with no policy, log, or run identity. The later overhaul removed both generic helper surfaces: `mechanics` and `shape` are no longer public module paths, normalisation is private core behaviour for outcome/settlement/process transport plus a flow-private helper, and container substitution lives privately in flow's `Gather` (`packages/futures/docs/architecture-overhaul-tracker.md:26-34`).

**4. No size budget.** The 5,000-line rule is scrapped: a line count measured the wrong thing, and a library that exists to absorb duplicated mechanics grows as it does so. The guardrail test is deleted rather than repaired. What remains is structural, not numeric: zero runtime dependencies, standard library only, no sibling imports, and adoption bounded by what is genuinely generic.

Consequences and risks: the old `sequence_extensions.graph` module path is gone without a shim, because a shim keeps the old name alive and the reframe exists to remove it. The pins in the flow and umbrella package metadata name `sequence-extensions-futures`, now `==5.0.0`; `ProcessFuture` and the intermediate `GraphFuture`/`GraphPool` design are gone. Documentation naming `graph` as the substrate is rewritten to the new identity, not string-substituted: the sentences that assert "substrate, not a product" or "retry stays outside" became false. Generated registers (`INDEX.md`, the archive register, `*.egg-info`) are refreshed by the tool that owns them, never hand-edited.

Non-goals: no seventh distribution; no flow policy moved down; `ext`, `runner`, and `gui` are untouched except for the rename. Verification: the full workspace suite is green, `ruff check packages tests` passes, the facade exposes the three public `Recursive*` surfaces and helper types, and `flow` calls the library through those surfaces instead of keeping its own copies.
