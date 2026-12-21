---
id: CP-083
type: capability
title: Run a flow at HPC through a recipe
summary: An operator or pipeline owner can run a campaign at HPC through ordinary flow tasks that submit and poll scheduler work, with per-attempt retry and timeout and a complete run log; the engine integrates no scheduler
date: 2026-12-21
status: current
---

# Run a flow at HPC through a recipe

## Purpose

The operator or pipeline owner running a campaign at HPC uses this capability to run ordinary flow tasks that submit and poll scheduler work; without it, each campaign needs its own scheduler driver outside the flow.

---

A campaign that needs a scheduler runs the same way as a local flow: ordinary tasks submit work to the scheduler and poll until it finishes, while the flow keeps retry, timeout, and the complete run record. The caller does not wire a scheduler adapter into the engine or learn a second execution model.

**The request** is "run this campaign on the cluster without building a scheduler driver."

**The goal** is to run an HPC campaign through ordinary flow tasks that submit and poll scheduler work, with per-attempt timeout and retry and a complete run log, and no scheduler integration.

**The observable outcome** is that a submit task hands work to the scheduler and a poll task waits for it to finish, a failing or timed-out attempt is retried under the step's policy, the completed run leaves one complete record, and the flow runs through the same task model with no scheduler adapter in the engine; a local shell launch does not itself reach HPC.

1. The operator or pipeline owner runs an HPC campaign through ordinary flow tasks that submit work to the scheduler and poll until it finishes.
2. Each attempt has its own timeout and retry policy; a failing or timed-out attempt is retried without a scheduler adapter.
3. A finished run leaves one complete run log naming every attempt, failure, skip, and the run's verdict.
4. The engine ships no scheduler integration; reaching the scheduler is a recipe the caller owns, not an adapter or dependency.
5. A local shell launch does not itself reach HPC; the recipe reaches the scheduler.

**Where it fits.** It consumes the flow package's (Retry, back off, and bound a task) capability and its (Audit a run) capability; starting from the local shell is (Start runs from a shell or pipeline) `CP-028`, which does not itself reach HPC, and running from a host program is (Run a flow through the headless runner) `CP-057`.

**Where it strains.** The recipe is caller-owned flow code: scheduler commands, scripts, polling intervals, and job states live in its tasks, and the engine never manages, cancels, or reschedules scheduler jobs. Polling sees the scheduler's coarse job state rather than live progress, and a failed scheduler command is an ordinary task failure bounded by the task's retry and timeout policy.
