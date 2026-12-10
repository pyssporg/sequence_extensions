---
id: CP-061
type: capability
title: Read a step's records from the flow
summary: A held flow gives one step's records without reopening the log
date: 2026-12-10
status: current
---

# Read a step's records from the flow

## Purpose

The host program holding a finished flow uses this capability to read one step's records without reopening the log; without it, every check re-parses the whole file.

---

A host program that already holds the flow asks for the records of one step after the run. The answer is that step's attempts, verdicts, and timing, drawn from the same record the run wrote. No second run and no re-parse of the whole log is needed.

**The request** is "show me the records for this step."

**The goal** is to inspect one step's history without leaving the program or scanning the whole run.

**The observable outcome** is that the caller receives the records for the chosen step; other steps' records are not returned; the records are the ones the run wrote, not a re-enactment.

1. The caller can ask for one step's records after the run.
2. The returned records match what the run log holds for that step.
3. Asking for a step that ran several times returns all of its attempts.
4. A step that did not run returns no attempt records.
5. Reading does not re-run the step or rewrite the log.

**The evidence** is that the public inspection path is not yet built, so no test yet proves reading one step's records from a held flow.

**Where it fits.** It reads from the same account as (See what a run did) `CP-024` and (Audit a run) `CP-020`, narrowed to one step.

**Where it strains.** The records are the run's records; an inspection that wrote no record has nothing to return.
