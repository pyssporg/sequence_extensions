---
id: CP-028
type: capability
title: Start runs from a shell or pipeline
summary: The flow-runner shell application starts flows from Make, CI, cron, and batch scripts over the core library — choose the plan and flow, branch on the outcome, keep the run log as the artifact
date: 2026-10-16
status: current
---

# Start runs from a shell or pipeline

## Purpose

The pipeline owner starting a flow from a Makefile, CI job, cron entry, or batch
script uses this standalone shell application to launch and select it; without
it, every run needs its own driver script.

---

A Makefile, CI job, cron entry, or batch script starts a flow without a driver
script per run: it names the plan and the flow when the run starts, branches on
the outcome, and keeps the run log as its artifact.

**The request** is "start this flow from the shell, with no driver script per
run."

**The goal** is to let one plan document per environment or variant carry the
inputs, step policy, and run options, while the pipeline still decides which
code, which plan, and which flow apply, so a variant is a different plan and not
a different flow.

**The observable outcome** is that the pipeline starts the selected flow from a
plan, gets the run's verdict when the process ends, and finds a complete run log
where it asked for one.

1. The plan supplies the flow's inputs, so a variant is a different plan with no
   code change.
2. The process outcome tells the pipeline success, a failed run, or a usage or
   configuration error before any step ran.
3. Listing the flows in the code needs no plan, and naming one flow is enough
   when the code holds several.
4. A plan that is unreadable, in the wrong format, or does not fit the flow, or
   an unknown flow, stops before any step runs and is reported as a
   configuration error.
5. On exit, the run's verdict and the log location are reported, and the run
   log is complete.

**The evidence** is `packages/runner/tests/test_runner.py`.

**Where it fits.** Plan format, precedence, and inputs are (Set a run's
parameters outside the code) `CP-026`; embedding as a library is (Embed the
engine in a host application) `CP-027`.

**Where it strains.** It starts a run on the machine where the command is typed;
it does not itself reach HPC.
