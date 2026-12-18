---
id: CP-079
type: capability
title: Read the failure set of a run
summary: A run's settled failures and dependency-blocked skips are readable even when the root succeeded, while the root verdict stays separate
date: 2026-12-14
status: current
---

# Read the failure set of a run

## Purpose

The engineer deciding what to re-run uses this capability to read the settled failing work of a run; without it, a background child failure stays invisible when the root succeeded.

---

A root may return success while work it started in the background failed, or while a failed dependency prevented downstream work from starting. The engineer needs the full failure picture independently of the root's verdict.

**The request** is "tell me what failed, including work the root never waited for, without trusting the verdict alone."

**The goal** is a failure list separate from the root verdict, naming settled failures and dependency-blocked skips so the engineer can decide what to re-run.

**The observable outcome** is that the run exposes every step that failed and every step skipped because a dependency failed, including work the root did not wait for; the same list appears on the returned run and in the closing record; the root's verdict stays the root's outcome; cancelled and unfinished work are not failures; and an empty list means no settled failure or dependency-blocked skip.

1. A step that failed is listed even when the root succeeded and never waited for it.
2. A step skipped because a dependency failed is listed as failed work; cancelled and unfinished work are not.
3. The failure list matches between the returned run and the closing record and is present only when such work exists.
4. The root's verdict stays the root's outcome; a failed background child neither rewrites a successful root verdict nor hides behind it.
5. Work that failed and then succeeded on retry is not a failure and leaves no settled failure entry.

**Where it fits.** The complete record is (Audit a run) `CP-020`; the policy behind each try is (See the policy an attempt actually used) `CP-078`; the occurrence a failure belongs to is (Identify one occurrence among repeats) `CP-077`; deciding what to re-run from the list is (Decide what to re-run from a failure set) `CP-083`.

**Where it strains.** The list names where failed or dependency-blocked work lies in the step tree, not caller payloads; cancelled and unfinished work are excluded, and the next action is (Decide what to re-run from a failure set) `CP-083`.
