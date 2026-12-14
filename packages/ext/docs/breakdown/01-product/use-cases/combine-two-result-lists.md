---
id: CP-071
type: capability
title: Combine two result lists
summary: Take the shared or combined items of two lists with duplicates removed, in the caller's order and tolerating unhashable items
date: 2026-12-14
status: current
---

# Combine two result lists

## Purpose

The analyst reconciling two result lists uses this capability to take what both contain or what either contains without hand-writing membership and deduplication; without it, each comparison reimplements order and duplicate handling differently.

---

Two lists hold results from two passes and the analyst needs the shared items and the combined items. Repeated values must appear once, and the order should read as the caller's list rather than as an incidental set order.

**The request** is "give me what both lists share and what either one contains."

**The goal** is an order-preserving, duplicate-free result in which the first list sets the order and repeated values appear once.

**The observable outcome** is that `intersect` returns the items of the first list that also occur in the second, `union` returns the first list followed by the unseen items of the second, duplicates collapse to their first appearance, and neither input is modified.

1. `intersect` returns only the shared items.
2. `union` returns the items of the first list followed by the unseen items of the second.
3. A repeated value appears once in either result.
4. Either helper accepts a tuple or a set as the other side; a set's members are ordered before comparison.
5. Neither input is modified.

**The evidence** is `packages/ext/tests/test_list_ext.py::test_intersect_basic`, `test_intersect_empty`, `test_intersect_with_tuple`, `test_union_basic`, `test_union_dedup`, and `test_union_with_set`. The tests assert membership and de-duplication, not exact order: `test_intersect_basic` and `test_union_basic` compare `set(r)`. Neither helper is exercised on unhashable items, so support for lists of lists or dicts is read from the source, not proven by a test.

**Where it fits.** The lists being reconciled are shaped by (Chain sequence transformations) `CP-063`; the same values are queried one at a time by (Ask predicate and membership questions) `CP-070`.

**Where it strains.** The comparison is eager and in memory. Unhashable items are matched pairwise, so a large unhashable input costs quadratic scans. A set side is sorted deterministically, not kept in its iteration order.

