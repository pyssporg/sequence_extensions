---
id: CP-029
type: capability
title: Keep a run log byte-stable for reference storage
summary: Reference mode: fixed_clock pins run id, timing, worker, and record order — identical runs produce byte-identical log files
date: 2026-10-19
status: current
---

# Keep a run log byte-stable for reference storage

## Purpose

The pipeline or test-suite owner storing golden log files uses this capability
to keep identical runs byte-identical; without it, wall-clock timestamps,
durations, worker names, and completion order dirty the tree.

---

Reference mode pins run id, timing, worker, and record order so that identical
runs produce byte-identical log files, opt-in while normal runs keep real
timestamps.

**The request** is "store run logs as golden reference files in git without the
tree churning."

**The goal** is to keep execution facts real — what ran, where in the node tree,
on which inputs, with which outcome — and to keep the mode opt-in so normal runs
still carry real timestamps.

**The observable outcome** is that `fixed_clock` is off by default and
`RunOptions(fixed_clock=True)` enables it for the top-level run.

1. The run id pins to `<node>-fixed`, so a sequential run overwrites the same
   file with no accumulation while a concurrent fixed writer raises.
2. Engine-written timing pins to `1970-01-01T00:00:00+00:00`, `duration_ms`
   to `0`, and `worker` to a constant.
3. Records are written at close in canonical order — `run_start`, nodes by
   path / parent attempt / attempt / inputs, `run_end` — with `seq` assigned
   in that order.
4. Nested mapping keys are sorted, mixed-type sets are ordered, and lines are
   strict JSON so a lone surrogate cannot break a write.
5. Two identical runs produce byte-identical log files in thread and process
   mode alike.
6. A fixed run rejects run-level retries while nested node fan-out is ordered
   by `path`, `parent_attempt`, attempt, and inputs so the single log stays
   byte-identical.

**The evidence** is `tests/flow/test_runlog.py`; `tests/flow/test_run.py`;
`tests/flow/test_hardening.py`; `tests/e2e/test_flows.py`.

**Where it fits.** Semantic comparison of two runs is
(Verify two runs executed identically) `CP-025`.

**Where it strains.** The decision and its trade-offs are
(Reference-mode decision) `DR-016`.
