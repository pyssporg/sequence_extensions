---
id: CP-063
type: capability
title: Chain sequence transformations
summary: Keep, scale, compare, and reduce a result set in one readable chain; the input stays unchanged and empty results follow the documented contract
date: 2026-12-10
status: current
---

# Chain sequence transformations

## Purpose

The analyst shaping a result set uses this capability to apply several sequence operations without writing a loop per step; without it, the same work becomes temporary lists and one-off index code.

---

A result set arrives as a sequence of values. The analyst needs to keep the finished cases, scale the kept values, compare adjacent values, and reduce the result to one number, while keeping the original data available for another pass.

**The request** is "apply these steps in order without writing a loop per step."

**The goal** is a chain that returns a value the caller can keep working with at every stage and leaves the input unchanged.

**The observable outcome** is that a chain of keep, scale, compare-adjacent, and reduce steps produces the expected values; empty or too-short input follows the documented empty-result or error contract; and the original sequence is unchanged.

1. A chain of keep, scale, compare-adjacent, and reduce steps produces the expected values.
2. A too-short input follows the documented empty-result contract instead of failing halfway through the chain.
3. An aggregation on an empty input reports the documented error.
4. The order of the surviving values is preserved through the chain.

**The evidence** is `packages/ext/tests/test_list_ext.py::test_map`, `test_filter`, `test_reduce`, `test_window`, `test_window_select_n_greater_than_len`, `test_average_empty_raises`, and `packages/ext/tests/test_examples.py:17` (`test_list_example_projections`), which runs `packages/ext/examples/list_examples.py:10` (`finished_runs`), `:15` (`case_names`), and `:20` (`score_values`), and `packages/ext/tests/test_examples.py:24` (`test_list_example_summaries`), which runs `packages/ext/examples/list_examples.py:25` (`mean_score`), `:36` (`moving_averages`), and `:41` (`total_score`).

**Where it fits.** Moving between sequences and keyed records is (Reshape results between sequences and keyed records) `CP-064`; following a recursive chain is (Walk a recursive chain with a bound) `CP-065`.

**Where it strains.** The chain is in memory and eager; a caller streaming a
very large source still owns the iteration and any back-pressure.
