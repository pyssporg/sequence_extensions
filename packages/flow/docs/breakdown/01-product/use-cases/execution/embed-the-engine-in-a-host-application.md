---
id: CP-027
type: capability
title: Embed the engine in a host application
summary: A host program runs flows as a library, sets options per call, and reads each verdict in code — no service, no global configuration, no dependencies
date: 2026-10-16
status: current
---

# Embed the engine in a host application

## Purpose

The host application owner embedding the engine uses this capability to run flows as a library and
read verdicts programmatically; without it, runs require a service, global configuration, or a parsed
log.

---

A service, notebook, or analysis application owns the process and runs flows as one component among
others, setting options per call and reading the returned verdict without parsing the record. The
request is to embed the engine in the application and read results programmatically; the goal is no
service, no global configuration to install or reset, and no runtime dependencies.

1. The host calls the library directly with per-call settings; no service, process-wide configuration,
   or import-order constraint is needed, and a successful call returns the result and run identity
   while a failed call raises and still exposes the run's report.
2. Per-tenant or per-request settings are separate values per call, including per-request step policy;
   the host chooses the record directory per call and can turn recording off.
3. Several campaigns run side by side in the host process, and compute-heavy work uses several cores of one machine.
4. The host deploys one import with no runtime dependencies; a host needing a graphical view or job
   control builds those itself, and running beyond one machine is out of scope.

**Evidence.** `packages/flow/tests/test_run.py:44` covers run identity, return value, failure carrying
the run, and recording on and off; `packages/flow/tests/test_options.py:41` covers per-call executor
options and disabled logging; `packages/flow/tests/test_plan_document.py:178` and `:267` cover
per-request step policy.

Running campaigns side by side is (Run flows concurrently in one process) `CP-023`; compute-heavy work
is (Run CPU-bound tasks in parallel) `CP-022`; shell launch is the runner package's shell entry point.
