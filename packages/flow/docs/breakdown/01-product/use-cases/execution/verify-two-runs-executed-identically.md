---
id: CP-025
type: capability
title: Verify two runs executed identically
summary: A re-run of the same code and inputs records the same execution facts, while order, clock, and placement stay out of those facts, so verification is an ordinary external diff
date: 2026-10-14
status: current
---

# Verify two runs executed identically

## Purpose

The engineer re-running a campaign after a move or upgrade uses this capability
to get execution facts that a plain comparison can verify; without it, order,
clock, and placement noise hides whether the run really changed.

---

A re-run of the same campaign on the same code and inputs records the same
execution facts; comparing two runs is an ordinary external diff.

**The request** is "did this re-run execute the same as before?"

**The goal** is execution facts that survive a plain comparison: the same code
and inputs give the same facts, and timing noise never enters them.

**The observable outcome** is that the run log carries each step's execution
facts — path, inputs, attempt, status, and outcome — as plain JSON; completion
order, clock readings, durations, placement, and the run's own identity stay
out of those facts; and any external tool can compare two logs without the
engine's help.

1. Two runs of the same campaign on the same code and inputs record the same
   execution facts.
2. Completion order, clock readings, durations, placement, and the run's own
   identity never count as execution facts.
3. Repeated identical executions are counted, not collapsed, so a changed
   fan-out count shows as an extra or missing occurrence.
4. The log is plain JSON: printable, storable, and diffable by any external
   tool; the product ships no comparison feature and never compares for the
   caller.
5. The log is written by the run itself; verification never re-executes,
   repairs, or rewrites it.

**The evidence** is `packages/flow/tests/e2e/test_flows.py` —
`test_the_same_flow_gives_the_same_bytes_twice` proves the same flow gives the
same log and artifact bytes twice, and `test_flow_matches_the_committed_reference`
proves each run matches the committed golden; `packages/flow/tests/e2e/golden.py`
— the byte comparison against the stored golden;
`packages/flow/tests/test_hardening.py` — `test_cyclic_and_deep_results_are_marked`,
`test_non_finite_floats_are_strict_json`, and
`test_jsonable_disambiguates_dict_key_collisions` prove awkward results serialize
deterministically; `packages/flow/tests/test_run.py::test_dependencies_instances_and_skips_keep_identity`
proves repeated submissions are recorded as distinct instances; and
`packages/flow/tests/test_exports.py::test_runlog_has_no_comparison_member`
proves `RunLog` ships no comparison member — comparison is external on the plain
JSON logs.

**Where it fits.** The compact account of one run is
(See what a run did) `CP-024`, and byte stability for reference storage is
(Keep a run log byte-stable for reference storage) `CP-029`.

**Where it strains.** Verification is done outside the engine, so the product
cannot prove a difference harmless; re-running completed work is out of scope.
