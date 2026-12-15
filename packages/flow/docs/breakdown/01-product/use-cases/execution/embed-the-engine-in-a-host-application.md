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

The host application owner embedding the engine uses this capability to run
flows as a library and read verdicts programmatically; without it, runs require
a service, global configuration, or a parsed log.

---

A service, notebook, or analysis application owns the process and runs flows as
one component among others, setting options per call and reading the returned
verdict without parsing the record.

**The request** is "embed the engine in my application and read the result
programmatically."

**The goal** is to have no service, no global configuration to install or reset,
and no runtime dependencies to deploy.

**The observable outcome** is that the host calls the library directly, with
per-call settings, and gets a verdict back; no service, no import-order
constraint, and no process-wide configuration is needed.

1. A host calls the library directly with per-call settings; no service, global
   configuration, or import-order constraint is needed.
2. A successful call returns the result and the run's identity; a failed call
   raises and still exposes the run's report.
3. Per-tenant or per-request settings are separate values per call, including
   per-request step policy; the host chooses the record directory per call and
   can turn recording off.
4. Several campaigns run side by side in the host process, and compute-heavy
   work uses several cores of one machine.
5. The host deploys one import with no runtime dependencies; a host that needs a
   graphical view or job control builds those itself.

**The evidence** is `packages/flow/tests/test_run.py` — run identity, return value,
failure carrying the run, recording on and off; `packages/flow/tests/test_options.py`
— per-call executor options and disabled logging;
`packages/flow/tests/test_plan_document.py::test_override_targets_identity_and_rejects_bare_name`
and `test_plan_loaded_policy_and_override_precedence` — per-request step policy.

**Where it fits.** Running campaigns side by side is
(Run flows concurrently in one process) `CP-023`; compute-heavy work is
(Run CPU-bound tasks in parallel) `CP-022`; shell launch is
(Start runs from a shell or pipeline) `CP-028`.

**Where it strains.** A host that needs a graphical view or job control builds
those itself, and running beyond one machine is out of scope.
