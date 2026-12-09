---
id: CP-027
type: capability
title: Embed the engine in a host application
summary: Host application calls execute_flow with per-call RunOptions, reads the returned Run — no service, no global configuration, no dependencies
date: 2026-10-16
status: current
---

# Embed the engine in a host application

## Purpose

The host application owner embedding the engine uses this capability to run
flows as a library and read verdicts programmatically; without it, runs require
a service, global configuration, or a parsed log.

---

A service, notebook, or analysis application owns the process and runs flows as
one component among others, calling `execute_flow` with per-call options and
reading the returned `Run` without parsing the log.

**The request** is "embed the engine in my application and read the result
programmatically."

**The goal** is to have no service, no global configuration to install or reset,
and no runtime dependencies to deploy.

**The observable outcome** is that
`execute_flow(node, ..., options=RunOptions(...))` is the only run entry point,
with no import-order constraint and no process-wide configuration; a successful
call returns a `Run` with `result`, `run_id`, `node`, `status`, `log`,
`duration_ms`, `attempt`, and `error`, while a failure raises with `.run`
attached; per-tenant or per-request settings are different `RunOptions` values,
with `node_defaults` carrying per-request node policy; the host picks the log
directory per call and `log=None` disables run logging; runs run side by side in
the host process (Run flows concurrently in one process) `CP-023` and CPU-bound
work runs on `ProcessGraphPool` (Run CPU-bound tasks in parallel) `CP-022`; and
the host deploys one import (Shipped surface) `INFO-002`.

**The evidence** is `tests/flow/test_run.py`; `tests/flow/test_options.py`.

**Where it fits.** The host archives run logs beside its own data or turns run
logging off; CLI launch is (Start runs from a shell or pipeline) `CP-028`.

**Where it strains.** Running at HPC is
(Running flows local and at HPC) `INFO-012`, and run options and
node-default mechanics belong to (Engine design) `INFO-011`.
