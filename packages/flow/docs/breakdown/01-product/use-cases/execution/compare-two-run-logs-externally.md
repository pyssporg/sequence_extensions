---
id: CP-085
type: capability
title: Compare two run logs externally
summary: The logs are plain JSON that any external tool can diff, repeated identical executions are counted, and the product ships no comparison member
date: 2026-12-15
status: current
---

# Compare two run logs externally

## Purpose

The reviewer comparing two runs uses this capability to diff plain JSON logs with any external tool while the product ships no comparison feature; without it, comparison waits on engine code.

---

A reviewer comparing a flow before and after a change takes two run logs and
issues in the ordinary diff tool they already use; the logs are plain JSON, and
the product provides them, not the comparison.

**The request** is "compare these two run logs without writing engine code."

**The goal** is to compare two logs with any external tool while the product
ships no comparison feature and never compares for the caller.

**The observable outcome** is that the log is plain JSON — printable, storable,
and diffable by any external tool — and `RunLog` ships no comparison member.

1. The log is plain JSON: printable, storable, and diffable by any external
   tool.
2. The product ships no comparison feature and never compares for the caller;
   `RunLog` has no comparison member.
3. Repeated identical executions stay distinct in the log so an external
   comparison sees a changed fan-out count as an extra or missing occurrence,
   under (Verify two runs executed identically) `CP-025`.

**The evidence** is `packages/flow/tests/test_exports.py::test_runlog_has_no_comparison_member`,
which proves `RunLog` ships no comparison member — comparison is external on the
plain JSON logs.

**Where it fits.** The execution facts a re-run reproduces are
(Verify two runs executed identically) `CP-025`; the compact account of one run is
(See what a run did) `CP-024`; byte stability for reference storage is
(Keep a run log byte-stable for reference storage) `CP-029`.

**Where it strains.** The product provides the logs, not the comparison, so it
cannot prove a difference harmless; re-running completed work is out of scope.
