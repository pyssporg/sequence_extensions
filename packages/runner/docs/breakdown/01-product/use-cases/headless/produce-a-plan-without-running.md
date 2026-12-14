---
id: CP-081
type: capability
title: Produce a plan without running
summary: The integrator or reviewer asks for the plan only and gets the flow-plan/2 document for review or handoff, with the run absent and no node executed
date: 2026-12-14
status: current
---

# Produce a plan without running

## Purpose

The integrator or reviewer preparing a run uses this capability to get the
plan document alone, with no run attached; without it, the only way to see the
plan is to execute the flow.

---

A host that wants to inspect or hand off a run asks for the plan only. `run_flow(..., plan_only=True)` builds the document from the seed or accepts a supplied one, merges overrides in order, gates the schema, and returns a `HeadlessRun` whose `run` is `None`; no node executes and no run log is written.

**The request** is "give me the plan this run would use, without running it."

**The goal** is to name a flow and its inputs and get back the exact `flow-plan/2` document that would be executed, so a reviewer or another host can inspect or carry it, with nothing executed.

**The observable outcome** is that the returned document carries the `flow-plan/2` schema, the run is absent, the projection reports the run as `None`, overrides are merged in order without mutating a supplied document, and the run writes no log.

1. `run_flow(..., plan_only=True)` returns a `HeadlessRun` whose `document` carries the `flow-plan/2` schema and whose `run` is `None`.
2. A seed supplies the root parameters; each override is merged in order after planning, and a supplied document is not mutated.
3. `to_dict()` returns the plan under `plan` and reports `run` as `None`.
4. Nothing executes: no node is called, and no run log directory or file appears where the run would have written one.
5. The returned document is the execution input: the same call without `plan_only` runs the gated document (`headless.py:215`).

**The evidence** is `packages/runner/tests/test_headless.py:149` (`test_plan_only_returns_a_document_without_a_run`) and `packages/runner/tests/test_headless.py:172` (`test_overrides_are_applied_in_order`). Those tests prove the plan-only unit, the frozen projection, the absent log, and override order; no test compares a plan-only document with the document of the later execution, so outcome 5 is the branch order in `headless.py:215` and `headless.py:217`, not a tested equality.

**Where it fits.** It consumes (Run a flow from a host program) `CP-057`; a flow name or parameter surface comes from (Discover what a module can run) `CP-080`. It precedes (Read the verdict of a headless run) `CP-082` for the caller that later executes the same plan.

**Where it strains.** It returns the plan; it does not persist it, edit it afterwards, or show it anywhere. The caller writes it or passes it on, and supplies any override itself.
