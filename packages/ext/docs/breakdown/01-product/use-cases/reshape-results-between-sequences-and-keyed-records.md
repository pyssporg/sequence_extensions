---
id: CP-064
type: capability
title: Reshape results between sequences and keyed records
summary: Tie parallel columns into keyed records and read one entry by key without hand-written index loops; a length mismatch is reported before any partial record
date: 2026-12-10
status: current
---

# Reshape results between sequences and keyed records

## Purpose

The engineer assembling a report from parallel columns uses this capability to move between ordered values and keyed records without hand-written pairing loops; without it, names and values drift apart in ad-hoc index code.

---

The engineer has case names and scores as parallel columns and needs a record keyed by case name, plus a lookup by key, without hand-written index pairing that lets names and values drift apart.

**The request** is "tie these names to their values, then read one entry by key."

**The goal** is the same data reshaped between an ordered sequence and a keyed record without losing which name belongs to which value.

**The observable outcome** is that parallel columns become keyed records in the input order, a length mismatch stops before a partial record is returned, a lookup returns the matching entry with its key and value, and the input is unchanged.

1. Parallel columns become keyed records in the same order as the inputs.
2. A length mismatch reports an error before any partial record is returned.
3. A lookup returns the first or last matching entry as a key-and-value pair.
4. The input columns and record are unchanged.

**Where it fits.** Chaining transformations over the values is (Chain sequence transformations) `CP-063`; walking a recursive chain is (Walk a recursive chain with a bound) `CP-065`; inverting the resulting record is (Merge and invert keyed maps) `CP-072`; rendering it as report text is (Render and coerce for reports) `CP-074`.

**Where it strains.** It is not a dataframe: there is no schema, join, or grouping.
