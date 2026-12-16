---
id: CP-070
type: capability
title: Ask predicate and membership questions
summary: Ask all/any, membership, and exactly-one questions over a list or mapping and get the documented not-found error, not a silent miss
date: 2026-12-14
status: current
---

# Ask predicate and membership questions

## Purpose

The developer checking a result set before acting on it uses this capability to ask all, any, membership, and exactly-one questions without retyping a scan per question; without it, every check rebuilds the same loop and drifts on the not-found case.

---

A list or a keyed record arrives and the developer must decide whether every item passes, whether at least one does, whether a value is present, and which single item is meant. The same questions must behave predictably when nothing matches.

**The request** is "tell me whether these results pass my condition, and which one I mean."

**The goal** is a one-shot answer over a list and the matching predicate questions over a mapping, with the not-found and not-exactly-one cases reported as the documented errors.

**The observable outcome** is that the boolean questions answer from the data directly, a lookup returns the matching item or pair, a missing match raises the documented error instead of returning a placeholder, and the input is unchanged.

1. `all`, `any`, `contains`, and `is_empty` answer from the list without building an intermediate copy.
2. `all` and `any` over a mapping answer on values when no predicate is given, and on `(key, value)` pairs when one is.
3. `first` and `last` return the first or last matching list item, or the matching mapping entry as a pair with `.key` and `.value`.
4. `first` and `last` raise `IndexError` when no item or pair matches; `single` raises `ValueError` when the filtered length is not exactly one.
5. The input is unchanged by any question.

**The evidence** is `packages/ext/tests/test_list_ext.py::test_all`, `test_any`, `test_contains`, `test_is_empty`, `test_single`, `test_single_empty_and_zero_match`, `test_get_first_error`, `test_first`, `test_last`, and `packages/ext/tests/test_dict_ext.py::test_all`, `test_any`, `test_first`, `test_first_no_match_raises_index_error`, `test_last`, `test_last_no_match_raises_index_error`; `packages/ext/tests/test_examples.py:32` (`test_list_example_lookup_and_join`) also runs `packages/ext/examples/list_examples.py:46` (`safe_item`). No test calls `last` on an empty list, so that `IndexError` is read from the source, not proven by a test.

**Where it fits.** The values these questions run over are shaped by (Chain sequence transformations) `CP-063`; the matching entry a lookup returns is reshaped by (Reshape results between sequences and keyed records) `CP-064`.

**Where it strains.** A mapping answers `all`, `any`, `first`, and `last` only; membership, exactly-one, and emptiness are list-side helpers. A predicate runs per item in order, so an expensive predicate is paid on every question.
