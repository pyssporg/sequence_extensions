---
id: INFO-027
type: info
title: What is out of scope
summary: No scheduling, no flow-code editing, no multi-user service
date: 2026-11-12
status: current
---

# What is out of scope

## Purpose

The reader deciding what the local GUI refuses uses this leaf to keep scope bounded; without it, scheduling, code editing, and multi-user service look like GUI work.

---

The GUI is a local single-user preview and run tool; scheduling, code editing, history, and multi-user service stay out.

- The GUI binds `127.0.0.1:8765` by default and has no accounts, roles, or auth.
- The `flow-plan/3` JSON document is edited in memory and imported or exported; `.py` files are read-only and the GUI writes no project files.
- The author edits the `@node` module outside the GUI, because node-code editing is not part of the GUI (Who uses the GUI) `INFO-026`.
- Each run starts from the browser; batch, cron, and HPC submission stay with `flow-runner` (How the GUI relates to the engine and CLI) `INFO-028`.
- Each job writes its own directory under `.seq_ext_gui/jobs`, with no run-history database and no cross-run query.
- The graph shows node dependencies only, not result data, so there is no plotting.
- Process-group cancel is POSIX only, so Windows and macOS stay unverified.
