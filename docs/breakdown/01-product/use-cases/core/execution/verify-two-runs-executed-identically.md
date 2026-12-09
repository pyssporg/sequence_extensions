---
id: CP-025
type: capability
title: Verify two runs executed identically
summary: Same code and same inputs must execute the same — every node, every attempt, same outcomes — with completion order, clock readings, and worker identity never counting as differences
date: 2026-10-14
status: current
---

# Verify two runs executed identically

## Purpose

The engineer re-running a campaign after a move or upgrade uses this capability
to decide whether it executed identically; without it, line-by-line comparison
reports order, clock, and worker noise as differences.

---

Two runs of the same campaign on the same code and inputs compare equal when
completion order, clock readings, durations, and worker names are excluded.

**The request** is "did this re-run execute the same as before?"

**The goal** is to pinpoint a real difference instead of the noise that
line-by-line comparison reports.

**The observable outcome** is that two runs of the same campaign on the same
code and inputs compare equal; a different outcome is pinpointed as node path,
inputs, attempt, and exactly which facts differ; work in one run but not the
other is listed; repeated identical executions are counted, not collapsed, so a
changed fan-out count shows as an extra or missing `occurrence`; completion
order, clock readings, durations, worker names, and the run's own identity never
count as differences; and the comparison result is plain data, printable,
storable, and passable to other tools.

**The evidence** is `tests/flow/test_runlog_tools.py` — two real two-stage runs
compare equal; a flaky difference pinpointed to node path, inputs, attempt, and
fields; extra work listed; timing-only differences ignored; what counts as equal
stated as policy; `tests/flow/test_hardening.py` — a changed number of identical
calls and a reordered multiset.

**Where it fits.** The compact account of one run is
(See what a run did) `CP-024`.

**Where it strains.** Re-running completed work is out of scope, the comparison
never executes anything, and how the need is met belongs to
(Shipped surface) `INFO-002` and (Engine design) `INFO-011`.
