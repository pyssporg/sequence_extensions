---
id: CP-073
type: capability
title: Aggregate a result set
summary: Summarize a result set as its mean, an extreme, or a caller's fold, with empty input reported as an error rather than a placeholder
date: 2026-12-14
status: current
---

# Aggregate a result set

## Purpose

The analyst summarizing a result set uses this capability to get its mean, largest, smallest, or a caller's fold without writing the loop; without it, each summary rechecks emptiness and error behavior on its own.

---

A list of numeric results needs one summary number for a report. An empty list must be reported as an error rather than silently becoming zero or a placeholder.

**The request** is "boil these results down to one number."

**The goal** is the mean, largest, smallest, or a caller's fold over the list, with empty input reported as an error where the operation defines one.

**The observable outcome** is that the mean, the extremes, and a caller's fold return the expected summary; an empty input reports an error for the mean and the extremes; non-numeric input for the mean reports an error; and the input is unchanged.

1. The mean of a non-empty numeric list is its arithmetic mean.
2. The mean on an empty list or on non-numeric items reports an error.
3. The largest and smallest items are returned, and an empty list reports an error.
4. A caller's fold combines the items in list order through the caller's two-item rule.
5. The input is unchanged.

**Where it fits.** The values being summarized are shaped by (Chain sequence transformations) `CP-063`; the summary itself is rendered for a report by (Render and coerce for reports) `CP-074`.

**Where it strains.** Every summary works over a materialized list. A caller's fold runs in list order and assumes the caller's rule is stable across that order; it has no documented empty-list behavior of its own.
