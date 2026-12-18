---
id: CP-072
type: capability
title: Merge and invert keyed maps
summary: Merge several keyed records under an explicit conflict rule, invert one for reverse lookup, and build a keyed record from a list
date: 2026-12-14
status: current
---

# Merge and invert keyed maps

## Purpose

The engineer consolidating several keyed records uses this capability to merge them under an explicit conflict rule and invert a record for reverse lookup without hand-written update loops; without it, key precedence and value collisions are decided ad hoc per call site.

---

Several keyed records or parallel columns must become one map, a duplicate key needs a stated winner, and an inverse must support reverse lookup. The same data also has to become a keyed record from a list.

**The request** is "merge these keyed records under the rule I choose, and look them up backwards."

**The goal** is one map built from several with a stated conflict winner, plus an inverse that maps values to keys under a stated collision rule.

**The observable outcome** is that merging with the first record winning keeps the first record's value on a shared key, merging with the other record winning lets the other record win, an inverse maps each value to a key with the last key winning on a collision, a list becomes a keyed record through keys, values, or transformation rules, a length mismatch stops before a partial record, and the original data is unchanged.

1. Merging keyed records with first-wins keeps the first record's value on a shared key.
2. Merging keyed records with other-wins lets the other record win and returns a new record.
3. Inverting a keyed record maps values to keys; when several keys share a value, the last key wins.
4. Building a keyed record from a list uses caller-supplied keys, values, or transformation rules, and a length mismatch reports an error before any partial record is returned.
5. The original maps and lists are unchanged.

**Where it fits.** The parallel columns it consumes are tied together by (Reshape results between sequences and keyed records) `CP-064`; the merged map's entries are queried by (Ask predicate and membership questions) `CP-070`.

**Where it strains.** The conflict rules differ by operation: first-wins keeps the earlier record's value while other-wins lets the later merge change it, so choosing the wrong one silently changes the map. An inverse is one-to-one by construction, so duplicate values collapse and the earlier key is lost. Merging expects keyed records; chaining non-record items fails rather than skipping them.
