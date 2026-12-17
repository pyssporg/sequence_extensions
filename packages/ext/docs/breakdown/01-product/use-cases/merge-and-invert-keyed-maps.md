---
id: CP-072
type: capability
title: Merge and invert keyed maps
summary: Chain, merge, and invert keyed records under an explicit conflict rule, and build a keyed record from a list
date: 2026-12-14
status: current
---

# Merge and invert keyed maps

## Purpose

The engineer consolidating several keyed records uses this capability to merge them under an explicit conflict rule and invert a record for reverse lookup without hand-written update loops; without it, key precedence and value collisions are decided ad hoc per call site.

---

Several keyed records or parallel columns must become one map, a duplicate key needs a stated winner, and an inverse must support reverse lookup. The same data also has to become a keyed record from a list, or a sequence of pairs with named fields.

**The request** is "merge these keyed records under the rule I choose, and look them up backwards."

**The goal** is one map built from several with the winning side on conflict stated by the helper used, plus an inverse that maps values to keys under a documented collision rule.

**The observable outcome** is that chaining keeps the first record's value on a shared key, merging lets the other record win, an inverse maps each value to a key with the last key winning on a collision, a list becomes a keyed record through keys, values, or functions, and the original data is unchanged.

1. `chainmap` chains mappings with first-wins on a shared key.
2. `union` merges with other-wins on a shared key and returns a new map.
3. `inverse` maps values to keys; when several keys share a value, the last key wins.
4. `to_dict_with_keys`, `to_dict_with_values`, and `to_dict_with_functions` build a keyed record from a list and raise `ValueError` on a length mismatch.
5. `dict_ext.to_named_tuple` exposes each entry as a pair with `.key` and `.value`.
6. The original maps and lists are unchanged.

**The evidence** is `packages/ext/tests/test_list_ext.py::test_chainmap`, `test_chainmap_duplicate_key_first_wins`, `test_chainmap_empty`, `test_chainmap_non_dict_items_raise`, `test_to_dict_with_keys`, `test_to_dict_with_values`, `test_to_dict_with_functions`, `test_to_dict_with_functions_key_func_only`, `test_to_dict_with_functions_no_funcs`, `test_to_dict_with_keys_mismatch_raises`, `test_to_dict_with_values_mismatch_raises`, and `packages/ext/tests/test_dict_ext.py::test_dict_union_returns_new_dict`, `test_dict_union_merge`, `test_inverse`, `test_inverse_collision_last_wins`, `test_to_named_tuple`, `test_to_named_tuple_empty`; `packages/ext/tests/test_examples.py:37` (`test_dict_example_records_and_queries`) also runs `packages/ext/examples/dict_examples.py:10` (`keyed_scores`) and `:32` (`inverse_records`).

**Where it fits.** The parallel columns it consumes are tied together by (Reshape results between sequences and keyed records) `CP-064`; the merged map's entries are queried by (Ask predicate and membership questions) `CP-070`.

**Where it strains.** The conflict rules differ by helper: chaining is first-wins while `union` is other-wins, so choosing the wrong one silently changes the map. An inverse is one-to-one by construction, so duplicate values collapse and the earlier key is lost.

