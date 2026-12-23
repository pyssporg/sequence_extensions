---
id: TEST-002
type: test
title: How a change is accepted end to end
summary: "GUI sample: plan shape, then a successful run"
date: 2026-11-12
status: current
---

# How a change is accepted end to end

## Purpose

The reader judging whether a GUI change is accepted uses this leaf to see the end-to-end acceptance bar; without it, done rests on ad hoc checks.

---

A UI or engine change is accepted when the shipped `imaginary_flow` sample plans, runs, and renders with the expected shape and result.

- Fresh selection returns `flow-plan/4` with real `root.id=0`, root-only strict structure when expansion is disabled, and no child body effects. Enabling root `auto_resolve` then returns 6 non-root nodes, 6 argument/gather edges, returned work to the root, and 3 root parameters (`simulations` is int with default 2).
- The shipped sample returns a list of 2 reports, each with count 10, max error `0.053742`, and `passed: true`, with status ok.
- The same plan renders `root → prepare_data → two simulate/postprocess pairs → gather`, the log streams to done, and the console has no JS errors.
- `test_examples.py` plans, resolves, runs, and re-plans the shipped sample, including changing `simulations` to 3, and the integration API tests check a real-worker plan and resolve.
- The GUI resolve integration test plans `inspect_pipeline`, resolves `expand_branches` to 7 nodes (`expand_branches`, `prepare_data`, 2 `simulate`, 2 `postprocess`, `gather`) with no `_out/runs` log, edits `simulate` #1 `gain` to 0.5, and resolves `simulate` #1: the `simulate` #1 and `prepare_data` snapshots are provisional, the `simulation_0` output has model gain 0.5, the `simulation_1` output is absent, and `simulate` #2 stays unresolved.
- Left-button double-click on a graph node resolves that occurrence, and toggling the node editor's `auto_resolve` checkbox persists the flag through re-planning for the selected identity only.
- The sample inspection CLI resolves only `expand_branches` initially, expands 2 branches to 3, overrides `simulate#1.gain` to 0.5, and leaves the other branch unresolved.
- The browser side is a hand walkthrough, so this bar is only as repeatable as that check.
- A UI or engine change that breaks one of these numbers is not accepted.
