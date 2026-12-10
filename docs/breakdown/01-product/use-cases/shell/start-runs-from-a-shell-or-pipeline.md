---
id: CP-028
type: capability
title: Start runs from a shell or pipeline
summary: The flow-runner shell application starts flows from Make, CI, cron, and batch scripts over the core library — select the root with --flow, branch on exit codes, keep the run log as the artifact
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
entry, or batch script starts a flow through it, selects the root on the command
line, branches on the outcome, and archives the run log as its artifact. It
consumes the core library's API and adds no core capability of its own.

**The request** is "start this flow from the shell, with no driver script per
run."

**The goal** is to let one plan document per environment or variant carry the
inputs, node policy, and run options, while the pipeline picks the file, names
the module, and selects the root on the command line so the plan never stores
the selection.

**The observable outcome** is that `flow-runner PLAN.json --module MODULE`
starts the selected root node, `--flow NAME` selects it when the module has
several, and `--log DIR` overrides the log location.

1. Root inputs arrive as keyword arguments from the plan's `parameters`.
2. Exit codes carry the verdict, 0 for success, 1 for run failure, and 2 for
   usage or config error.
3. `--list` enumerates the nodes in the module and needs no plan while
   `--flow` names the root.
4. A bad plan (invalid JSON, wrong schema, a plan that does not fit the flow)
   or an unknown flow fails with exit 2 before any node has run.
5. The account line names status and log path, with the run log complete when
   the process exits.

**The evidence** is `tests/runner/test_runner.py`.

**Where it fits.** Plan format, precedence, and inputs are
(Set a run's parameters outside the code) `CP-026`; embedding as a
library is (Embed the engine in a host application) `CP-027`.

**Where it strains.** Running at HPC is
(Running flows local and at HPC) `INFO-012`, and install and release
steps are (Install, run, and maintain) `INFO-007`.
