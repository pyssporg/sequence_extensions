---
id: CP-080
type: capability
title: Apply node policy and fan out from a reusable sub-workflow
summary: Node policy set on a reused sub-workflow bounds that node's own attempt; inner steps and returned work need their own policy to be bounded, and fan-out inside it works at a concurrency limit of one
date: 2026-12-15
status: current
---

# Apply node policy and fan out from a reusable sub-workflow

## Purpose

The team applying retry or time-limit policy to a reused sub-workflow uses this capability to know
that policy bounds that node's own attempt, that inner steps and returned work need their own policy
to be bounded, and that fan-out inside a concurrency limit of one still works; without it, policy is
assumed to cover every nested step or fan-out fails at low concurrency.

---

Node policy declared on a reused sub-workflow bounds that node's own attempt: a retry reruns the sub-workflow body as a new attempt of the sub-workflow, and a time limit bounds that attempt. Inner steps and returned work need their own policy to be bounded, and a sub-workflow failure is recorded once on the sub-workflow and once on the failing child. Fan-out from inside the sub-workflow works even at a concurrency limit of one.

**The request** is "apply node policy on a reusable sub-workflow, bound the steps that may hang with their own policy, and let it fan out."

**The goal** is policy applied where each attempt is bounded — on the sub-workflow node and on inner steps that need their own limit — while fan-out inside the sub-workflow keeps working.

**The observable outcome** is that a retry on the sub-workflow reruns its body as a new attempt of the sub-workflow, its time limit bounds that attempt alone, and a sub-workflow failure is recorded once for the sub-workflow and once for the failing child. Inner steps and returned work run under their own policy; a parent's limit does not bound them. Fan-out inside the reused sub-workflow works at a concurrency limit of one. A timed-out attempt is abandoned, and its late result never enters the record.

1. Retrying the sub-workflow reruns its body as a new attempt of the sub-workflow rather than retrying one inner step.
2. A time limit on the sub-workflow bounds that node's own attempt only, and each retry gets a fresh limit.
3. Inner steps and returned work need their own timeout policy to be bounded; a parent's time limit does not bound them.
4. A failure is recorded once for the sub-workflow and once for the failing child.
5. Fan-out inside the reused sub-workflow works at a concurrency limit of one.
6. Work that runs on another core cannot itself start nested work; that fan-out must be started in the parent, and a timed-out attempt's late result never enters the record.

**Where it fits.** The composition capability is (Reuse a sub-workflow as one step) `CP-030`; byte stability of nested fan-out is (Keep a run log byte-stable for reference storage) `CP-029`.

**Where it strains.** Work that runs on another core cannot itself start nested work, so that fan-out must be built in the parent. Policy on a node bounds that node's own attempt, so a composite's time limit does not bound its returned children or inner steps; each step that may hang needs its own timeout.
