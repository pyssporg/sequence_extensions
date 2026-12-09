---
id: CP-033
type: capability
title: Override an input for one node occurrence
summary: One edited plan document targets one occurrence by identity, or every occurrence of a kind by name; explicit values written in code keep winning
date: 2026-11-11
status: current
---

# Override an input for one node occurrence

## Purpose

An operator who knows exactly which call to change uses this capability to
target one node occurrence by identity, or every occurrence by name, while
explicit values written in code keep winning.

---

An operator who knows exactly which call to change asks: "set tolerance to 0.7
for the second evaluation in this run." The node entry carries the canonical
identity — `name`, `path`, and `instance` — and the override reaches that one
occurrence.

**The request** is "set tolerance to 0.7 for the second evaluation in this run."

**The goal** is that the node entry carries the canonical identity — `name`,
`path`, and `instance` — and the override reaches that one occurrence, while
omitting `path` and `instance` keeps the name-wide behavior: "set tolerance to
0.7 for every evaluation in this run." Explicit values written in code keep
winning in both forms.

**The observable outcome** is that a node override with both `path` and
`instance` changes exactly that occurrence and leaves other occurrences of the
name untouched. A node override with neither field changes every node sharing
that name. Providing only one of `path` and `instance`, or an identity absent
from the document, is rejected before the run starts. A parameter the code
passes explicitly is never overridden by the document.

**The evidence** is `tests/flow/test_plan_document.py`.

**Where it fits.** This leaf owns the per-occurrence tuning need: one change
lands on one call; the legacy name-wide form remains available.

**Where it strains.** Overrides merge into a run as `RunOptions.parameters` per
(Build-mode plan pass: pre-execution flow graph for non-programmers) `IMP-023`.
The file-driven run options and node defaults are (Set a run's
parameters outside the code) `CP-026`.
