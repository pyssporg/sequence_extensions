---
id: CP-027
type: capability
title: Embed the engine in a host application
summary: A host program runs flows as a library and reads each verdict in code, with no service, no global configuration, and no runtime dependencies
date: 2026-10-16
status: current
---

# Embed the engine in a host application

## Purpose

The host application owner embedding the engine uses this capability to run flows as a library and read verdicts programmatically; without it, runs require a service, global configuration, or a parsed log.

---

A service, notebook, or analysis application owns its process and runs flows as one component among others, needing returned verdicts in code and failures without parsing the record. The owner wants no service, no global configuration to install or reset, and no runtime dependencies.

**The request** is "embed the engine in my application and read results programmatically."

**The goal** is an embedded component with separate settings per call, isolated tenants and requests, a returned result and run identity on success, a surfaced error and run report on failure, optional recording, and a single zero-dependency import.

**The observable outcome** is that the host calls the library directly with per-call settings; no service, process-wide configuration, or import-order setup is required. A successful call returns the result and run identity; a failed call surfaces the error and still exposes the run's report. Per-tenant or per-request settings are separate, including per-request step policy; the host chooses where the record goes or turns recording off; the host deploys one import with no runtime dependencies beyond the Python standard library.

1. The host calls the library directly with settings per call; no service, process-wide configuration, or import-order setup is required.
2. A successful call returns the result and run identity; a failed call surfaces the error and still exposes the run's report.
3. Per-tenant or per-request settings are separate per call, including per-request step policy.
4. The host chooses where the record goes or turns recording off, and one import brings the engine with no runtime dependencies beyond the Python standard library.
5. Running campaigns side by side and using several cores for compute-heavy work are separate capabilities; graphical view, job control, and multi-machine runs are outside this capability.

**Where it fits.** Running campaigns side by side is (Run flows concurrently in one process) `CP-023`; compute-heavy work is (Run CPU-bound tasks in parallel) `CP-022`; storing reference logs is (Keep a run log byte-stable for reference storage) `CP-029`; shell launch belongs to the runner package's shell application.

**Where it strains.** A host needing a graphical view or job control builds those itself, and running beyond one machine is out of scope. Zero runtime dependencies means the Python standard library only.
