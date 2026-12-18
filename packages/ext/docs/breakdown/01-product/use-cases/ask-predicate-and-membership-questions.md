---
id: CP-070
type: capability
title: Ask predicate and membership questions
summary: Ask whether every item passes, some item passes, a value is present, a set is empty, or exactly one item matches, with a missing match reported rather than silently missed
date: 2026-12-14
status: current
---

# Ask predicate and membership questions

## Purpose

The developer checking a result set before acting on it uses this capability to ask every-item, some-item, membership, emptiness, and exactly-one questions without retyping a scan per question; without it, every check rebuilds the same loop and drifts on the not-found case.

---

A list or a keyed record arrives and the developer must decide whether every item passes, whether at least one does, whether a value is present, whether there is nothing, and which single item is meant. The same questions must behave predictably when nothing matches.

**The request** is "tell me whether these results pass my condition, and which one I mean."

**The goal** is a one-shot answer over a list and matching predicate questions over a keyed record, with the not-found and not-exactly-one cases reported as errors rather than silent substitutes.

**The observable outcome** is that the yes-or-no questions answer from the data directly, a lookup returns the matching list item or the matching record entry as a key-and-value pair, a missing match reports an error instead of a placeholder, and the input is unchanged.

1. Every-item, at-least-one, membership, and emptiness questions answer from the data directly.
2. Over a keyed record, every-item and at-least-one questions use values when no predicate is given and key-and-value pairs when one is.
3. A first-or-last lookup returns the first or last matching list item, or the matching record entry as a key-and-value pair.
4. A lookup with no match reports an error; an exactly-one lookup reports an error when the filtered count is not one.
5. Any question leaves the input unchanged.

**Where it fits.** The values these questions run over are shaped by (Chain sequence transformations) `CP-063`; the matching entry a lookup returns is reshaped by (Reshape results between sequences and keyed records) `CP-064`.

**Where it strains.** A keyed record answers every-item, at-least-one, first, and last questions only; membership, exactly-one, and emptiness are list-side. A predicate runs per item in order, so an expensive predicate is paid on every question.
