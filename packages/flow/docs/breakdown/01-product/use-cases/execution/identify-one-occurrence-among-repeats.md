---
id: CP-077
type: capability
title: Identify one occurrence among repeats
summary: Repeated submissions of one step are told apart by a stable identity matched to the submission, not by record order
date: 2026-12-14
status: current
---

# Identify one occurrence among repeats

## Purpose

The engineer reading a fan-out's results uses this capability to map each result or failure to the occurrence that produced it; without it, repeated submissions of one name collapse into one indistinguishable record.

---

A fan-out submits the same step name many times, and the engineer reading the results needs to know which submission produced each result or failure even when work finishes out of order. Repeated submissions must not collapse into one entry.

**The request** is "tell me which repeated submission produced this result or failure."

**The goal** is that every submitted occurrence has a stable identity matched to its submission, not to record order.

**The observable outcome** is that each submission gets a distinct stable identity; a retry of one occurrence keeps that occurrence's identity; the same step name under different parents stays distinct; and each result or failure lands on the occurrence that produced it.

1. Every submitted occurrence is distinct from its repeated siblings, and its identity does not change when results finish or are written out of order.
2. A retried occurrence keeps one identity across its tries, so retries are not mistaken for new occurrences.
3. Occurrences of the same step name under different parents remain distinct; ignoring the parent pairs the wrong occurrences.
4. Each result or failure is attributed to the occurrence the engine submitted; the record does not label the caller's payload with that identity.
5. Identity stays stable in reference storage as well, where arrival timing is removed.

**Where it fits.** The complete record is (Audit a run) `CP-020`; the policy each occurrence ran under is (See the policy an attempt actually used) `CP-078`; failed work is (Read the failure set of a run) `CP-079`; matching results and failures to occurrences is (Match a result or failure to its occurrence) `CP-081`.

**Where it strains.** The identity names the occurrence the engine submitted, not the caller's payload. Parent context is part of the identity, so a reader that ignores it pairs the wrong occurrences.
