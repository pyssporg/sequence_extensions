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

The engineer deciding what to re-run uses this capability to read the settled
failing paths; without it, a fire-and-forget child failure stays invisible when
the root verdict is ok.

---

`Run.failed_nodes` and the closing `run_end.failed_nodes` list the paths of
submitted nodes whose settled future carries an exception, plus never-attempted
nodes the graph cancelled behind a failed dependency, including work the root
never gathered; the run's `status` stays the root verdict, and the reader
decides what to re-run from that set.

**The request** is "what failed in this run, including work the root never
waited for?"

**The goal** is to get the failure set independently of the root verdict, so a
reader can decide what to re-run without trusting `status` alone.

**The observable outcome** is that a run whose root returns ok while a forgotten
child raised exposes the child's path in both `Run.failed_nodes` and
`run_end.failed_nodes`, with `status` still ok; a node that fails once and
succeeds on retry is absent from the set.

1. `Run.failed_nodes` is a sorted tuple of the paths of submitted nodes whose
   settled future carries an exception, plus never-attempted nodes the graph
   cancelled behind a failed dependency.
2. The closing `run_end` record carries the same paths as lists in
   `failed_nodes`, and the field is present whenever the set is non-empty.
3. A fire-and-forget child failure appears even when `status` is `ok`; the status
   stays the root verdict.
4. A node that failed and then succeeded within its retry budget is not in the
   set.
5. The reader decides what to re-run from the set, not from `status`; the set
   names paths, not instances, so repeated occurrences of one path collapse to
   one entry and the node records (Identify one occurrence among repeats)
   `CP-077` identify which occurrence.

**The evidence** is `packages/flow/tests/test_hardening.py:113` —
`test_fire_and_forget_failure_is_listed_in_failed_nodes`, which asserts
`run.failed_nodes == (("root", "bad"),)` with `run.status == "ok"` and the same
path in `run_end`; `test_retried_then_successful_node_is_not_a_failure` at
`packages/flow/tests/test_hardening.py:130`, which asserts an empty set after a
retry succeeds; `packages/flow/tests/test_process_pool.py:122` —
`test_process_retry_success_is_not_a_failed_node`, where a process retry
succeeds and stays out of the set;
`packages/flow/tests/e2e/ref/failing_campaign.jsonl:12`, whose pinned `run_end`
carries `failed_nodes` for `transform` and `validate`, with the scenario in
`packages/flow/tests/e2e/ref/failing_campaign/case.md:12`.

**Where it fits.** The complete record the set lives in is
(Audit a run) `CP-020`; the policy behind each attempt is
(See the policy an attempt actually used) `CP-078`; the occurrence a failing
path belongs to is (Identify one occurrence among repeats) `CP-077`.

**Where it strains.** The set holds settled failures and dependency-blocked
skips: a node the run cancelled itself, or one left unfinished, is neither a
success nor a listed failure. `status` can be ok
with a non-empty set, so a reader that reads only the verdict misses failures;
the converse is not offered — an empty set does not prove every step produced
the value the caller wanted.
