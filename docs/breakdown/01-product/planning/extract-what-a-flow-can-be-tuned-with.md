---
id: CP-032
type: capability
title: Extract what a flow can be tuned with
summary: A stable input manifest — every settable input of the flow and its nodes, which are required, what each defaults to
date: 2026-11-11
status: current
---

# Extract what a flow can be tuned with

## Purpose

An operator tuning a flow they did not write uses this capability to learn
every input's name, type, required or optional status, and default before
touching the run.

---

An operator tuning a flow they did not write asks: "tell me every input this
flow takes, which are required, and what each defaults to — before I touch the
run." The answer is a complete, stable input manifest: name, type,
required/optional, default value; the same manifest every time for the same
flow.

**The request** is "tell me every input this flow takes, which are required, and
what each defaults to — before I touch the run."

**The goal** is a complete, stable input manifest: name, type,
required/optional, default value; the same manifest every time for the same
flow.

**The observable outcome** is that the manifest lists the root's user-facing
inputs and every node's settable inputs, with type, required/optional, and
default. Dependency edges are not inputs: a node's future arguments never
appear in the manifest. The manifest is a projection of the plan document:
identical flows give identical manifests.

**The evidence** is `tests/flow/test_plan_document.py`.

**Where it fits.** This leaf owns the pre-execution input-survey need: name,
type, required/optional, default.

**Where it strains.** How the parameter surface is derived is
(Build-mode plan pass: pre-execution flow graph for non-programmers) `IMP-023`.
Overriding the inputs is (Override an input for one node occurrence) `CP-033`.
