---
id: CP-081
type: capability
title: Match a result or failure to its occurrence
summary: A reader can match a result or failure to the one occurrence that produced it without relying on record order, while identity limits stay explicit
date: 2026-12-15
status: current
---

# Match a result or failure to its occurrence

## Purpose

The engineer reading a fan-out's results uses this capability to match each result or failure to the occurrence that produced it without depending on record order; without it, repeated submissions collapse into one indistinguishable record.

---

A fan-out submits the same step name many times and results or failures arrive in any order. The engineer needs to match a returned result or failure to exactly one submission from the record alone, not from arrival order.

**The request** is "tell me which repeated submission produced this result or failure."

**The goal** is a match from a result or failure to one occurrence that does not depend on record order, with the limits of that identity explicit.

**The observable outcome** is that a result or failure is matched to exactly one occurrence by its recorded identity, without relying on record order; repeated submissions have distinct identities; the same step name under different parents stays distinct; a retried occurrence remains one occurrence; and the record names the occurrence the engine submitted, not the caller's payload.

1. A result or failure is matched to exactly one occurrence from its recorded identity without relying on the order results finished or were written.
2. Repeated submissions of one step under one parent carry distinct identities; retrying one does not turn it into a second occurrence.
3. The same step name under different parents is distinguished by its parent context; ignoring that context pairs the wrong occurrences.
4. The record names the occurrence the engine submitted; it does not require or add that identity to the caller's payload.

**Where it fits.** The complete record is (Audit a run) `CP-020`; failed work is (Read the failure set of a run) `CP-079`; the policy each occurrence ran under is (See the policy an attempt actually used) `CP-078`; identity assignment is (Identify one occurrence among repeats) `CP-077`.

**Where it strains.** The identity names the engine-submitted occurrence, not the caller's payload; parent context is required; there is no separate lookup, repair, or ordering operation, and record order is never part of the match.
