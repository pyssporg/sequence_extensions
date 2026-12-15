---
id: CP-083
type: capability
title: Decide what to re-run from a failure set
summary: The reader re-runs from the failing paths while remembering the set holds settled failures and dependency skips, names paths not instances, and an empty set proves only no settled failure
date: 2026-12-15
status: current
---

# Decide what to re-run from a failure set

## Purpose

The engineer deciding what to re-run uses this capability to interpret the failure set without trusting the run verdict; without it, retried successes, path-only entries, and cancelled work are misread.

---

The failure set is a decision input, not a verdict substitute. The reader decides
what to re-run from the set, not from `status`, and remembers what the set does
and does not contain.

**The request** is "what should I re-run after this run?"

**The goal** is to decide what to re-run from the failure set rather than the
root verdict alone.

**The observable outcome** is that a node that failed once and succeeded within
its retry budget is absent from the set, and repeated occurrences of one path
collapse to one entry while the node records identify which occurrence.

1. A node that failed and then succeeded within its retry budget is not in the
   set.
2. The reader decides what to re-run from the set, not from `status`; the set
   names paths, not instances, so repeated occurrences of one path collapse to
   one entry and the node records (Identify one occurrence among repeats) `CP-077` identify which occurrence.

**The evidence** is `packages/flow/tests/test_hardening.py:130` —
`test_retried_then_successful_node_is_not_a_failure`, which asserts an empty set
after a retry succeeds; `packages/flow/tests/test_process_pool.py:122` —
`test_process_retry_success_is_not_a_failed_node`, where a process retry
succeeds and stays out of the set.

**Where it fits.** The failure set itself is (Read the failure set of a run) `CP-079`; the occurrence a failing path belongs to is (Identify one occurrence among repeats) `CP-077`; the complete record is (Audit a run) `CP-020`.

**Where it strains.** The set holds settled failures and dependency-blocked
skips: a node the run cancelled itself, or one left unfinished, is neither a
success nor a listed failure. `status` can be ok with a non-empty set, so a
reader that reads only the verdict misses failures; the converse is not offered
— an empty set does not prove every step produced the value the caller wanted.
