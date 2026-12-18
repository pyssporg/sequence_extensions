---
id: CP-071
type: capability
title: Combine two result lists
summary: Take the shared or combined items of two result lists with duplicates removed, in the caller's order, including nested items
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

**The observable outcome** is that the shared result contains the items of the first list that also occur in the second, the combined result contains the first list followed by the unseen items of the second, duplicates collapse to their first appearance, and neither input is modified.

1. The shared result contains only items present in both lists.
2. The combined result contains the items of the first list followed by the unseen items of the second.
3. A repeated value appears once in either result, at its first appearance.
4. Either side may be a tuple or a set; a set contributes its members in a deterministic order, and nested items such as lists or keyed records are accepted.
5. Neither input is modified.

**Where it fits.** The lists being reconciled are shaped by (Chain sequence transformations) `CP-063`; the same values are queried one at a time by (Ask predicate and membership questions) `CP-070`.

**Where it strains.** The comparison works in memory and builds the full result. A large nested input costs more than a large sequence of scalars.
