---
id: CP-020
type: capability
title: Audit a run
summary: Every run leaves one complete, ordered record — each attempt, each skip, and the run's verdict, readable with plain tools
date: 2026-10-14
status: current
---

# Audit a run

## Purpose

The engineer defending a run's verdict uses this capability to keep one complete ordered record
of every attempt and skip; without it, the verdict cannot name what failed or produced what.

---

One complete ordered record makes a run's verdict defensible: it names which case ran, which failed on which attempt, what value each produced, and when. The record outlives the run and is complete the moment the campaign returns.

**The request** is "prove what happened in this run."

**The goal** is one complete, ordered, readable record of every attempt, skip, and verdict that outlives the run.

**The observable outcome** is that the record is complete the moment the run returns and can be read later with ordinary tools, one entry per line, greppable and diffable. Each case's attempts are numbered in order, a failed attempt appears before the successful retry, a step whose dependency failed gets one record marking it skipped, and the run's verdict names the failure. A failed run still leaves the records it produced and explains the failure without re-running it.

1. The record is complete when the run returns: every attempt, every skip, and the run's verdict are present in order.
2. A case's attempts are numbered in order, with a failed attempt recorded before the successful retry.
3. A step whose dependency failed never starts and gets exactly one record marking it skipped.
4. The record is plain text, one entry per line, greppable and diffable with ordinary tools.
5. A failed run still leaves the records it produced and explains the failure; replay is out of scope, and a re-run is a fresh run.

**Where it fits.** The retry behavior that produces the attempts is (Retry, back off, and bound a task) `CP-019`; the record's failure list is (Read the failure set of a run) `CP-079`.

**Where it strains.** Replay by re-execution is out of scope: the record proves what ran, and a re-run is a fresh run.
