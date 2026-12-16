---
id: CP-079
type: capability
title: Read the failure set of a run
summary: The settled failing paths are visible on the run and in its closing record even when the root succeeded, and the run's status stays the root verdict
date: 2026-12-14
status: current
---

# Read the failure set of a run

## Purpose

The engineer deciding what to re-run uses this capability to read the settled failing paths; without
it, a fire-and-forget child failure stays invisible when the root verdict is ok.

---

`Run.failed_nodes` and the closing `run_end.failed_nodes` list the paths of submitted nodes whose settled future carries an
exception, plus never-attempted nodes the graph cancelled behind a failed dependency, including work the root never gathered;
`status` stays the root verdict. The request is what failed including work the root never waited for; the goal is that set
independently of `status`, so the reader decides what to re-run without trusting the verdict.

1. `Run.failed_nodes` is a sorted tuple of those paths; the closing `run_end` record carries the same
   paths as lists in `failed_nodes`, present whenever the set is non-empty.
2. A run whose root returns ok while a forgotten child raised exposes the child's path in both fields
   with `status` still ok; a fire-and-forget child failure appears even when `status` is `ok`, and the
   status stays the root verdict.

**Evidence.** `packages/flow/tests/test_hardening.py:113` has
`test_fire_and_forget_failure_is_listed_in_failed_nodes`, asserting
`run.failed_nodes == (("root", "bad"),)` with `run.status == "ok"` and the same path in `run_end`;
`packages/flow/tests/e2e/ref/failing_campaign.jsonl:12` has the pinned `run_end` carrying `failed_nodes`
for `transform` and `validate`, with the scenario in
`packages/flow/tests/e2e/ref/failing_campaign/case.md:12`.

The complete record is (Audit a run) `CP-020`; the policy behind each attempt is (See the policy an attempt actually used)
`CP-078`; the occurrence a failing path belongs to is (Identify one occurrence among repeats) `CP-077`; deciding what to re-run is
(Decide what to re-run from a failure set) `CP-083`. The set holds settled failures and dependency-blocked skips; cancelled and
unfinished work, path-only entries, and the meaning of an empty set are `CP-083`.
