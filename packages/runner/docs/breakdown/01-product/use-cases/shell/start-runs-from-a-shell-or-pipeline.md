---
id: CP-028
type: capability
title: Start runs from a shell or pipeline
summary: A pipeline owner can start a selected flow from a shell or batch job without a driver script, branch on the process outcome, and keep the complete run log as the artifact on normal engine return
date: 2026-10-16
status: current
---

# Start runs from a shell or pipeline

## Purpose

The pipeline owner starting a flow from a Makefile, CI job, cron entry, or batch script uses this standalone shell application to launch and select it; without it, every run needs its own driver script.

---

A Makefile, CI job, cron entry, or batch script starts a flow without a driver script per run: it names the plan and code, uses the current plan's real root, branches on the outcome, and keeps the run log as its artifact.

**The request** is "start this flow from the shell, with no driver script per run."

**The goal** is to let one plan per environment or variant carry the real root, known structure, inputs, and step policy, while the pipeline decides which code and plan apply, so a variant is a different plan and not a different flow.

**The observable outcome** is that the pipeline starts the selected flow from a plan, gets the run's verdict when the process ends, can branch on success, a failed run, or a usage or configuration error before any step ran, and, on normal engine return, finds a complete run log where it asked for one.

1. The current plan supplies its real root, known structure, inputs, and step policy, so a variant is a different plan with no code change.
2. The process outcome tells the pipeline success, a failed run, or a usage or configuration error before any step ran.
3. The shell uses a current plan's real root and checks any explicit name against it; older markers fail before any body. It lists available flows without a plan.
4. A plan that is unreadable, in the wrong format, or does not fit the flow, a missing required input, or an unknown flow stops before any step runs and is reported as a configuration error.
5. On normal engine return, the run's verdict and the log location are reported, and a complete run log is available where asked for.

**Where it fits.** The plan's inputs and policy are the flow package's (Set a flow's parameters outside the code) capability; the plan's shape before a run is its (See a flow before it runs) capability; launching from a host program is (Run a flow through the headless runner) `CP-057` and embedding the engine is its (Embed the engine in a host application) capability; the complete run record is its (Audit a run) capability.

**Where it strains.** It starts a local run on the machine where the command is typed and reads plans carrying plain data; it does not itself reach HPC (Run a flow at HPC through a recipe) `CP-083`, and runs needing live objects or process workers use a host program or a recipe. Host signals or hard termination can leave an incomplete record.
