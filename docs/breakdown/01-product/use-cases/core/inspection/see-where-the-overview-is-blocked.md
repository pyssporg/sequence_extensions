---
id: CP-047
type: capability
title: See where the overview is blocked
summary: The unresolved dependency that stops expansion is named, not invented
date: 2026-12-09
status: current
---

# See where the overview is blocked

## Purpose

The program author deciding whether an overview is complete uses this
capability to see where it stopped; without it, a partial view is mistaken
for the whole flow.

---

When resolution reaches a node whose dependency has not resolved, the
overview names that node and stops.

**The request** is "where did the overview stop, and why?"

**The goal** is to avoid treating a partial view as the whole flow.

**The observable outcome** is the blocked node and its unresolved dependency,
with no value invented for either.

**Where it fits.** It fits inside
(Inspect a flow before a run) `CP-045` and
(See nodes created inside a node) `CP-046`.

**Where it strains.** The blocked node's downstream subtree stays absent,
and no engine capability exists yet.
