---
id: CP-040
type: capability
title: Execute a flow and watch it run
summary: Start a run with edits applied and follow its log live
date: 2026-11-12
status: current
---

# Execute a flow and watch it run

## Purpose

The operator running the previewed flow uses this capability to start it with
the current edits and follow its log; without it, a run's progress and verdict
stay out of sight.

---

The operator executes the previewed flow with the current edits, watches
records arrive, and reads the final verdict.

**The request** is "run it as previewed and show me what happens."

**The goal** is a run that uses exactly the edits that were previewed.

**The observable outcome** is that records appear in the log as attempts
finish; the verdict names status, duration, result, error, failed nodes, and
the log location.

**Where it fits.** This closes the edit loop
(Edit an input the flow leaves settable) `CP-039` and leads to stop
(Stop a run) `CP-041` and failure reading
(Understand why a run failed) `CP-042`.

**Where it strains.** The log shows finished attempts only, so a node still
running has no line yet
(The run log streams while the run runs) `REQ-004`.
