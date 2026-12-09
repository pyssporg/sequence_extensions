---
id: CP-042
type: capability
title: Understand why a run failed
summary: See the failing node path, the error, and the verdict
date: 2026-11-12
status: current
---

# Understand why a run failed

## Purpose

The operator diagnosing a broken run uses this capability to read the failing
path, the error, and the verdict; without it, the fix is guesswork over an
opaque log.

---

A failed run shows the failing node path, the error, the status, and the log;
a plan or import error is reported before any node runs.

**The request** is "tell me what broke and where."

**The goal** is to fix the flow or the plan without guessing.

**The observable outcome** is that the verdict names failed nodes by path, the
error, the status, and the log, while a plan or import error arrives with no
run at all.

**Where it fits.** This closes a run
(Execute a flow and watch it run) `CP-040` and drives the next edit
(Edit an input the flow leaves settable) `CP-039` or plan export
(Save a plan edit) `CP-043`.

**Where it strains.** An error raised outside the flow's own record can arrive
without a node path.
