---
id: INFO-029
type: info
title: How the GUI is split into processes
summary: Browser, API, job manager, worker subprocess, engine adapter
date: 2026-11-12
status: current
---

# How the GUI is split into processes

## Purpose

The reader tracing a request through the GUI uses this leaf to see the four process boundaries; without it, browser, API, job manager, and worker blur into one process.

---

Four boundaries split the GUI: browser, HTTP API, job manager, and worker.

- The browser renders the plan and collects parameter edits; it runs no engine code.
- The HTTP API serves JSON and SSE; it never imports the engine or a user flow module.
- The job manager spawns one worker per job, enforces timeouts, kills the process group on cancel, and tails the run log.
- The worker calls the engine's headless run API to plan, resolve, or execute and writes one result file.
- `engine.py` is the worker's engine-facing module: it is the engine adapter that calls `flow_runner.headless` and keeps the GUI's planning policy (How the GUI stays decoupled from the engine) `INFO-047`.
