---
id: CP-085
type: capability
title: Compare two run logs externally
summary: A reviewer can diff two plain, exportable run logs with ordinary tools; repeated executions stay distinct and the product ships no comparison feature
date: 2026-12-15
status: current
---

# Compare two run logs externally

## Purpose

The reviewer comparing two runs uses this capability to diff plain run logs with any external tool; without it, comparison waits on engine code.

---

A reviewer comparing a flow before and after a change holds two run logs and uses the ordinary diff tool they already have. The product provides the records, not the comparison.

**The request** is "compare these two run logs without writing engine code."

**The goal** is logs plain enough for any external tool and no comparison feature inside the product, while the logs still keep every occurrence distinct.

**The observable outcome** is that each run's log is plain, printable, storable, exportable data that any ordinary diff tool can compare; repeated identical executions stay distinct so a changed count shows as an extra or missing occurrence; and the product ships no comparison feature and never decides for the caller whether a difference matters.

1. Each run's log is plain JSON lines that can be printed, stored, exported, and diffed by an ordinary external tool.
2. Comparing two logs is the reviewer's action; the product ships no comparison feature and never compares runs for the caller.
3. Repeated identical executions remain distinct in the log, so an external comparison sees a changed fan-out count as an extra or missing occurrence.
4. Identical runs stored in reference form compare clean, while differing runs show their differing execution facts.

**Where it fits.** The execution facts a re-run reproduces are (Verify two runs executed identically) `CP-025`; the compact account of one run is (See what a run did) `CP-024`; byte stability for reference storage is (Keep a run log byte-stable for reference storage) `CP-029`.

**Where it strains.** The product provides the logs, not the comparison, so it cannot prove a difference harmless; re-running completed work is out of scope. Normal runs differ in timing and placement, so a clean comparison needs reference storage or a reviewer who ignores that noise.
