---
id: CP-064
type: capability
title: Reshape results between sequences and keyed records
summary: Tie parallel columns into keyed records, read one pair, invert, and render text without hand-written zip loops
date: 2026-12-10
status: current
---

# Reshape results between sequences and keyed records

## Purpose

The engineer assembling a report from parallel columns uses this capability to move between ordered values and keyed records without hand-written zip loops; without it, names and values drift apart in ad-hoc index code.

---

The engineer has case names and scores as parallel columns and needs a record keyed by case name, a lookup by key, an inverse when scores are unique, and a text rendering for the report.

**The request** is "tie these names to their values, then read one pair by key."

**The goal** is to reshape the same data between an ordered sequence, a keyed record, and text without losing which name belongs to which value.

**The observable outcome** is that parallel columns become keyed records, a length mismatch stops before a partial record is returned, a lookup returns the matching pair, an inverse maps values back to keys when they are unique, and a keyed record renders as text.

1. Parallel columns become keyed records in the same order as the inputs.
2. A length mismatch reports an error before any partial record is returned.
3. A lookup returns the first or last matching pair as a pair with named key and value, not as an unnamed tuple.
4. An inverse maps values back to keys; when several keys share a value, the documented last-key-wins rule applies.
5. A keyed record renders as text with the documented separator.

**The evidence** is `packages/ext/tests/test_list_ext.py::test_to_dict_with_keys`, `test_to_dict_with_values`, `test_to_dict_with_keys_mismatch_raises`, `packages/ext/tests/test_dict_ext.py::test_inverse`, `test_first`, `test_to_string`, and `packages/ext/tests/test_examples.py:37` (`test_dict_example_records_and_queries`), which runs `packages/ext/examples/dict_examples.py:10` (`keyed_scores`), `:20` (`best_record`), `:27` (`rounded_records`), `:37` (`format_mapping`), and `packages/ext/examples/list_examples.py:51` (`join_values`).

**Where it fits.** Chaining transformations over the values is (Chain sequence transformations) `CP-063`; walking a recursive chain is (Walk a recursive chain with a bound) `CP-065`.

**Where it strains.** It is not a dataframe: there is no schema, join, or grouping. Duplicate values collapse in an inverse according to the documented rule.
