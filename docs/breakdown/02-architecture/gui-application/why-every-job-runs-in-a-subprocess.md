---
id: INFO-030
type: info
title: Why every job runs in a subprocess
summary: Fresh imports, crash isolation, and a process group to kill
date: 2026-11-12
status: current
---

# Why every job runs in a subprocess

## Purpose

The reader deciding whether a job can run in-process uses this leaf to see why it must not; without it, stale imports and crashes would reach the API.

---

A fresh worker process per job keeps saved edits visible and keeps crashes away from the API.

- A new process re-imports the flow file, so a saved edit cannot be hidden by stale `sys.modules`.
- Flow files with the same stem get distinct synthetic module names.
- An import error or hard crash kills only the worker, and the API keeps serving.
- The worker runs in its own session, so cancel and timeout kill the whole group.
- Each job is one request file in and one result file out (`INFO-038`).
- A preview is a plan job; it imports and plans the flow but starts no submitted node body and writes no run record (`CP-031`).
- Only an execute job writes a run record; a preview writes none, and Execute stays unavailable until a preview exists (`CP-031`).
- Every job pays interpreter and import startup, which is acceptable for a local GUI.
