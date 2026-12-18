---
id: CP-063
type: capability
title: Chain sequence transformations
summary: Keep, scale, compare adjacent values, and summarize a result set in one chain; the input stays unchanged and empty results follow the documented contract
date: 2026-12-10
status: current
---

# Chain sequence transformations

## Purpose

The analyst shaping a result set uses this capability to apply several sequence operations without writing a loop per step; without it, the same work becomes temporary lists and one-off index code.

---

A result set arrives as a sequence of values. The analyst needs to select the items to keep, scale them, compare adjacent values, and summarize the result to one number, while keeping the original data available for another pass.

**The request** is "apply these steps in order without writing a loop per step."

**The goal** is a chain that returns a value the caller can keep working with at every stage and leaves the input unchanged.

**The observable outcome** is that a chain of select, scale, compare-adjacent, and summarize steps produces the expected values; input too short for a requested comparison yields an empty result rather than failing midway; a comparison size below one is rejected as an error; a summary of an empty input reports an error; and the original sequence is unchanged.

1. Selecting, scaling, and comparing adjacent values return the expected results in the original order.
2. A comparison requested with a window larger than the input returns an empty result instead of failing halfway.
3. A comparison size below one is rejected as an error.
4. Summarizing an empty input reports an error rather than returning a placeholder.
5. The surviving values keep their order through the chain, and the input sequence is unchanged.

**Where it fits.** Moving between sequences and keyed records is (Reshape results between sequences and keyed records) `CP-064`; following a recursive chain is (Walk a recursive chain with a bound) `CP-065`.

**Where it strains.** The chain materializes its result in memory; a caller streaming a very large source still owns the iteration and any back-pressure.
