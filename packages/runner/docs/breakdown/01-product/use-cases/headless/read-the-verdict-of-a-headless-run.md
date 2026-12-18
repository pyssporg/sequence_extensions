---
id: CP-082
type: capability
title: Read the verdict of a headless run
summary: A host program or pipeline owner can read one finished run's outcome, result, duration, log location, and failure detail before deciding the next step; a plan-only result has no verdict
date: 2026-12-14
status: current
---

# Read the verdict of a headless run

## Purpose

The host program or pipeline owner deciding the next step uses this capability to read one finished run's verdict and supporting detail; without it, each caller re-derives the outcome from the raw run log.

---

A host program or pipeline needs one answer after a run finishes: how it ended, what it produced, how long it took, where the record is, and what failed. It reads that answer directly instead of opening the log or parsing free text; the shell also turns the same answer into a process outcome a pipeline can branch on.

**The request** is "tell me how the run ended, and where its record is."

**The goal** is one finished run's verdict — outcome, result, duration, log location, and any error or failed steps — read directly without parsing free text or opening the log.

**The observable outcome** is that the caller reads the verdict, duration, log location, result, and any error or failed steps from one finished result; a successful run's log location exists; a result that is not plain data is converted deterministically to plain data; a plan-only result reports no verdict; and the shell reports distinct process outcomes for success, a failed run, and a usage or configuration error before any step ran.

1. A finished run's verdict reports its outcome, result, duration, log location, and any error or failed steps from one readout.
2. A successful run names its flow, reports no error and no failed steps, and gives a log location that exists.
3. A result that is not plain data is converted deterministically to plain data, including sets, paths, bytes, non-finite numbers, and cycles.
4. The shell exposes distinct process outcomes for success, a failed run, and a usage or configuration error before any step ran, so a pipeline branches without parsing output.
5. A plan-only result reports no verdict.

**Where it fits.** The flow package's capabilities for reading a run are (See what a run did), (Read the failure set of a run), and (Audit a run). It consumes (Run a flow from a host program) `CP-057` and (Produce a plan without running) `CP-081`; discovery that chose the flow is (Discover what a module can run) `CP-080`, and the shell's process outcome is (Start runs from a shell or pipeline) `CP-028`.

**Where it strains.** The verdict is read after the unit returns; it is not live progress. A failed library call surfaces the failure with its run account rather than returning a verdict, while only the shell turns the same outcome into a process outcome. A host program branches on the in-code outcome and error, and the failed-step detail is only as complete as the run account and record behind it.
