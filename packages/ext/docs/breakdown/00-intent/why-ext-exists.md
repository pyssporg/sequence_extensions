---
id: INFO-050
type: info
title: Why ext exists
summary: A standalone, dependency-free functional toolbox over built-in lists, dicts, and generators; this workspace only hosts it
date: 2026-12-10
status: current
---

# Why ext exists

## Purpose

The Python developer reaching for a list, mapping, or generator helper uses this package instead of rewriting the same loop in every project; without it, each project grows its own uneven utility module.

---

`ext` is a general-purpose toolbox. It is a standalone, dependency-free functional-helper library over built-in `list`, `dict`, and generator types: it would exist in any Python project, and this workspace merely hosts it. A caller keeps working with values they already have and gains reusable transformations.

Three capability families share the one stable import path `sequence_extensions.ext`:

1. `list_ext` supplies functional map, filter, window, conversion, and predicate helpers over lists.
2. `dict_ext` supplies helpers of the same style over mappings and `(key, value)` pairs.
3. `gen_ext` supplies static helpers over generators and iterables.

The properties stay fixed. The runtime dependency set is empty, with the standard library as the only support. Results stay ordinary Python values the caller composes with their own code; there is no pipeline or dataframe model to learn, and public names import from one stable path.

It refuses to become a dataframe, an execution engine, or a scheduler; those concerns belong to other tools, and a helper here reaches into no other project's internals. The behaviour is proven by `packages/ext/tests/`.
