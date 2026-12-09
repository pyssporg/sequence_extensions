---
id: CP-031
type: capability
title: See a flow before it runs
summary: The complete pre-execution task graph, fan-out width, and parameter values, as one plan document; nothing executed, no log written
date: 2026-11-13
status: current
---

# See a flow before it runs

## Purpose

A non-programmer handed a predefined campaign uses this capability to see the
complete task graph, fan-out width, and parameter values before the run starts,
with nothing executed and no log written.

---

A non-programmer handed a predefined campaign asks: "show me what this run will
do before it starts" — which tasks, in which order, how wide each fan-out. The
answer is a complete picture of the run's task graph and fan-out width, with
nothing executed, no data touched, no log written.

**The request** is "show me what this run will do before it starts" — which
tasks, in which order, how wide each fan-out.

**The goal** is a complete picture of the run's task graph and fan-out width,
with nothing executed, no data touched, no log written.

**The observable outcome** is that one plan document lists every node in bind
order, its kind, its policy, and its incoming dependencies as explicit edges.
The document is deterministic: the same flow and inputs give the same plan. The
document validates against the published `flow-plan/2` JSON Schema, which the
GUI consumes (Deliverables) `INFO-002`. The run's body executes nothing beyond
pure orchestration during planning.

**The evidence** is `tests/flow/test_plan_document.py` and
`tests/flow/test_plan_schema.py`.

**Where it fits.** This leaf owns the pre-execution visibility need: the
complete graph, fan-out width, and parameter surface before any node runs.

**Where it strains.** How the plan pass works is
(Flow engine — one node primitive over the graph substrate) `INFO-011` and
(Build-mode plan pass: pre-execution flow graph for non-programmers) `IMP-023`.
The run-log view of what a run did is (See what a run did) `CP-024`.
