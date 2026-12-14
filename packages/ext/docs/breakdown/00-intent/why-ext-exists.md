---
id: INFO-050
type: info
title: Why ext exists
summary: Sequence work stays ordinary Python — composable helpers with no runtime dependency
date: 2026-12-10
status: current
---

# Why ext exists

## Purpose

The Python developer cleaning a result set uses this package to keep sequence work readable and dependency-free; without it, the same work becomes hand-written loops and one-off conversions.

---

`ext` exists because callers already hold lists, mappings, and generators and need to transform, filter, combine, or convert them. The package removes repetitive loops without introducing a new pipeline model; the caller keeps writing ordinary Python.

The package serves two related users: the analyst shaping a run report and the library author who needs a small sequence helper inside another tool. Both need the same properties: results stay in a form they can keep working with, the public names import from one stable path, and the runtime dependency set stays empty.

It refuses to become a dataframe, an execution engine, or a scheduler; it takes on none of those concerns, and a helper here reaches into no other project's internals.

Success means a caller can express a chain of transformations, a column-to-record conversion, and a bounded recursive walk in one readable expression each, with the behaviour covered by the package tests in `packages/ext/tests/`.
