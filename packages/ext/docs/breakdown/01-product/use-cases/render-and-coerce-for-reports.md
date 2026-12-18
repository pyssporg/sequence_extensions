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

The engineer producing report text uses this capability to coerce items to text or a type, filter by type, and join a list or keyed record into text without a formatting loop; without it, each report repeats conversion and separator code.

---

Values of mixed type must become report text. Some values need filtering by type, all of them may need coercing to one type, and a list or keyed record must join into one readable line with the separators the report already uses.

**The request** is "turn these values into the text my report shows, keeping only what fits."

**The goal** is text conversion and type filtering on a list, whole-list coercion to one type, and one joined string for a list or a keyed record with the chosen separators and optional wrapping text.

**The observable outcome** is that conversion and filtering return the expected items, a list or keyed record renders as one string with the chosen separator, and the optional leading or trailing separator or opening or closing text appear where asked.

1. Converting a list turns every item into its text equivalent; coercing applies a chosen type to every item.
2. Filtering keeps only items whose type matches the chosen type, including subtypes.
3. Joining a list uses the chosen separator and honours an optional leading or trailing separator and opening or closing text.
4. A keyed record converts keys and values independently and renders each entry as key and value separated by a colon, with entries joined by the chosen separator.
5. The input is unchanged.

**Where it fits.** The values being rendered are shaped by (Chain sequence transformations) `CP-063`; a keyed record is assembled by (Merge and invert keyed maps) `CP-072` before it is rendered here.

**Where it strains.** The renderers build the full text in memory and turn every item into text. They do not quote, escape, align, or pad columns, so any formatting beyond a separator stays with the caller. Type filtering matches subtypes, so a boolean counts as an integer.
