---
id: CP-074
type: capability
title: Render and coerce for reports
summary: Convert, filter by type, and join lists and keyed records into report text with the documented separators
date: 2026-12-14
status: current
---

# Render and coerce for reports

## Purpose

The engineer producing a report line uses this capability to coerce items to text or a type, keep only one type, and join a list or mapping into printable text without a formatting loop per report; without it, each report repeats conversion and separator code.

---

Values of mixed type must become report text. Some values need filtering by type, all of them may need coercing to one type, and a list or keyed record must join into one readable line with the separators the report already uses.

**The request** is "turn these values into the text my report shows, keeping only what fits."

**The goal** is text conversion and type filtering on a list, whole-list coercion to one type, and one joined string for a list or a mapping with the documented separators and affixes.

**The observable outcome** is that conversion and filtering return the expected items, a list or mapping renders as one string with the chosen separator, and the optional leading or trailing separator and prefix or suffix appear where asked.

1. `to_strings` converts every list item to its string equivalent.
2. `to_type` applies the given type to every item; `of_type` keeps items that satisfy `isinstance`, so subclasses are included.
3. `to_string` joins a list with the separator and honours the leading/trailing separator and the prefix/suffix.
4. `dict_ext.to_strings` converts keys and values independently.
5. `dict_ext.to_string` renders each entry as `key : value`, joined by the separator.

**The evidence** is `packages/ext/tests/test_list_ext.py::test_to_type`, `test_of_type`, `test_of_type_bool_vs_int_isinstance_semantics`, `test_to_string`, `test_to_string_pre`, `test_to_string_post`, `test_to_string_custom_separator`, `test_to_string_prefix_suffix`, and `packages/ext/tests/test_dict_ext.py::test_to_strings`, `test_to_strings_key_false`, `test_to_strings_value_false`, `test_to_string`, `test_to_string_custom_separator`; rendered lines are also checked by `packages/ext/tests/test_examples.py:32` (`test_list_example_lookup_and_join`), `:37` (`test_dict_example_records_and_queries`), and `:56` (`test_cli_runs_all_examples_by_default`), which run `packages/ext/examples/list_examples.py:51` (`join_values`) and `packages/ext/examples/dict_examples.py:37` (`format_mapping`). No test calls `list_ext.to_strings`; it is a thin alias of `to_type(str)` in the source, so its output is read from the source, not proven by a test.

**Where it fits.** The values being rendered are shaped by (Chain sequence transformations) `CP-063`; a keyed record is assembled by (Merge and invert keyed maps) `CP-072` before it is rendered here.

**Where it strains.** The renderers are eager and call `str` on every item. They do not quote, escape, align, or pad columns, so any formatting beyond a separator stays with the caller. `of_type` uses `isinstance`, so `True` counts as an `int`.

