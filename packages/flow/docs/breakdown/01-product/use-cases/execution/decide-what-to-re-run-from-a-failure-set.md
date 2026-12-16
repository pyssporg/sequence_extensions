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

The engineer deciding what to re-run uses this capability to interpret the failure set without
trusting the run verdict; without it, retried successes, path-only entries, and cancelled work
are misread.

---

The failure set is a decision input, not a verdict substitute: the reader decides what to re-run
from the set, not from `status`, and remembers what the set does and does not contain. The
request is "what should I re-run after this run?"; the goal is that decision from the failure
set rather than the root verdict alone.

1. A node that failed once and succeeded within its retry budget is absent from the set.
2. The reader decides from the set, not from `status`; the set names paths, not instances, so
   repeated occurrences of one path collapse to one entry while the node records
   (Identify one occurrence among repeats) `CP-077` identify which occurrence.

**Evidence.** `packages/flow/tests/test_hardening.py:130` has
`test_retried_then_successful_node_is_not_a_failure`, asserting an empty set after a retry
succeeds; `packages/flow/tests/test_process_pool.py:122` has
`test_process_retry_success_is_not_a_failed_node`, where a process retry succeeds and stays out.

The failure set itself is (Read the failure set of a run) `CP-079`; the occurrence a failing
path belongs to is (Identify one occurrence among repeats) `CP-077`; the complete record is
(Audit a run) `CP-020`. The set holds settled failures and dependency-blocked skips:
cancelled or unfinished work is neither success nor a listed failure. `status` can be `ok`
with a non-empty set, so reading only the verdict misses failures; an empty set does not prove
every step produced the value the caller wanted.
