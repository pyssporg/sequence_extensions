---
id: CP-073
type: capability
title: Aggregate a result set
summary: Reduce a result set to its mean, extreme, or a caller's fold, with empty input reported as the documented error
date: 2026-12-14
status: current
---

# Aggregate a result set

## Purpose

The analyst summarizing a result set uses this capability to get its mean, largest, smallest, or a custom reduction without writing the loop; without it, each summary rechecks emptiness and error behavior on its own.

---

A list of numeric results needs one summary number for a report. An empty list must be reported as the documented error rather than silently becoming zero or a placeholder.

**The request** is "boil these results down to one number."

**The goal** is the mean, maximum, minimum, or a caller's reduction over the list, with an empty input reported as the documented error.

**The observable outcome** is that the mean, the extremes, and a caller's fold return the expected summary, and an empty input raises the documented error where the contract names one.

1. `average` returns the arithmetic mean of a non-empty list.
2. `average` on an empty list raises `StatisticsError`; on non-numeric items it raises `TypeError`.
3. `max` and `min` return the extreme item and raise `ValueError` on an empty list.
4. `reduce` folds the list through the caller's two-argument function.
5. The input is unchanged.

**The evidence** is `packages/ext/tests/test_list_ext.py::test_average`, `test_average_empty_raises`, `test_average_non_numeric_raises`, `test_max_min`, and `test_reduce`; `packages/ext/tests/test_examples.py:24` (`test_list_example_summaries`) also runs `packages/ext/examples/list_examples.py:25` (`mean_score`), `:36` (`moving_averages`), and `:41` (`total_score`). No test covers `reduce` on an empty list: the helper passes straight to the standard library's `reduce`, which raises, but its docstring names no empty-list contract.

**Where it fits.** The values being summarized are shaped by (Chain sequence transformations) `CP-063`; the summary itself is rendered for a report by (Render and coerce for reports) `CP-074`.

**Where it strains.** Every aggregate is eager and needs a materialized list. `reduce` folds in list order and assumes the caller's function is stable across that order; it documents no empty-list behavior of its own.

