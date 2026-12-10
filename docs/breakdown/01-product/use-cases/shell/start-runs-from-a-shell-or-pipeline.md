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

`flow-runner` is the standalone shell application: a Makefile, CI job, cron
entry, or batch script starts a flow through it, chooses the plan and the flow
on the command line, branches on the outcome, and archives the run log as its
artifact. It consumes the core library and adds no core capability of its own.

**The request** is "start this flow from the shell, with no driver script per
run."

**The goal** is to let one plan document per environment or variant carry the
inputs, step policy, and run options, while the pipeline chooses where the flow
is defined, which plan applies, and which flow to run, so the plan never stores
that choice.

**The observable outcome** is that the pipeline starts the selected flow from a
plan, gets the run's verdict when the process ends, and finds a complete run log
at the location it chose.

1. The plan supplies the flow's inputs, so a variant is a different plan with no
   code change.
2. The process outcome tells the pipeline success, a failed run, or a usage or
   configuration error before any step ran.
3. Listing the flows in the code needs no plan, and naming one flow is enough
   when the code holds several.
4. A plan that is unreadable, in the wrong format, or does not fit the flow, or
   an unknown flow, stops before any step runs and is reported as a
   configuration error.
5. When the process exits, it has named the verdict and the log location, and
   the run log is complete.

**The evidence** is `tests/runner/test_runner.py`.

**Where it fits.** Plan format, precedence, and inputs are (Set a run's
parameters outside the code) `CP-026`; embedding as a library is (Embed the
engine in a host application) `CP-027`.

**Where it strains.** It starts a run on the machine where the command is typed;
it does not itself reach HPC.
