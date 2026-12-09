---
id: CP-048
type: capability
title: Treat overview values as provisional
summary: No run log is written and no value is reused by a later run
date: 2026-12-09
status: current
---

# Treat overview values as provisional

## Purpose

The auditor deciding whether an overview value can be trusted uses this
capability to keep it separate from a run result; without it, a provisional
value is read as executed truth.

---

Overview values are provisional: the overview writes no run log, and a later
run recomputes every value it needs.

**The request** is "can I treat this value as the run's result?"

**The goal** is to keep the run log the only executed truth.

**The observable outcome** is that overview values are labeled provisional,
no run log is written, and no value is reused by a later run.

**Where it fits.** It applies to every overview; the executed record is
(Audit a run) `CP-020` and
(See what a run did) `CP-024`.

**Where it strains.** A provisional value can differ from the later run
when the node is not pure, and no engine capability exists yet.
