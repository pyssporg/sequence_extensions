---
id: CP-079
type: capability
title: Read the failure set of a run
summary: A run's settled failures and dependency-blocked skips are readable at step level even when the root succeeded, while the root verdict stays separate
date: 2026-12-14
status: current
---

# Read the failure set of a run

## Purpose

The engineer deciding what to re-run uses this capability to read the settled failing work of a run; without it, a background child failure stays invisible when the root succeeded.

---

A root may return success while work it started in the background failed, or while a failed dependency prevented downstream work from starting. The engineer needs the full failure picture independently of the root's verdict to decide what to re-run. The list holds settled failures and steps blocked by a failed dependency; a step that failed once and succeeded within its retry budget is absent, and cancelled or unfinished work is neither a success nor a listed failure.

**The request** is "what should I re-run after this run, including work the root never waited for?"

**The goal** is a failure list separate from the root verdict, naming settled failures and dependency-blocked skips at step level so the engineer can decide what to re-run.

**The observable outcome** is that the run exposes every step that failed and every step skipped because a dependency failed, including work the root did not wait for; the list names work to re-run at step level, with repeated occurrences of the same step collapsed to one entry while the occurrence record identifies the failing one; the same list appears on the returned run and in the closing record; the root's verdict stays the root's outcome; cancelled and unfinished work are not failures; and an empty list proves only that no settled failure or dependency-blocked skip occurred, not that every value matched what the caller wanted.

1. A step that failed is listed even when the root succeeded and never waited for it; the root's verdict stays the root's outcome.
2. A step skipped because a dependency failed is listed as failed work; cancelled and unfinished work are not.
3. The failure list matches between the returned run and the closing record and is present only when such work exists.
4. Work that failed and then succeeded on retry is not a failure; the list names work to re-run at step level, repeated occurrences collapse to one entry, and the occurrence record identifies which one failed.
5. An empty list proves only that no settled step failed, and a run can finish successfully with a non-empty failure list.

**Where it fits.** The complete record, the effective policy behind each try, and the occurrence a failure belongs to are (Audit a run) `CP-020`.

**Where it strains.** The list names where failed or dependency-blocked work lies in the step tree, not caller payloads; cancelled and unfinished work are excluded, and an empty list does not prove every step produced the value the caller wanted.
