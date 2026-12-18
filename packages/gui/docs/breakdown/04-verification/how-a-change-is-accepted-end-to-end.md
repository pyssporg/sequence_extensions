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

- Evaluate returns schema `flow-plan/3` with no `root` key, no options block, 6 nodes (each with `auto_resolve`), 6 edges, and 3 root parameters (`simulations` is int with default 2).
- The shipped sample returns a list of 2 reports, each with count 10, max error `0.053742`, and `passed: true`, with status ok.
- The same plan renders `root → prepare_data → two simulate/postprocess pairs → gather`, the log streams to done, and the console has no JS errors.
- `test_examples.py` plans, runs, and re-plans the shipped sample, including changing `simulations` to 3, and the integration API tests check a real-worker evaluate.
- The sample inspection CLI resolves only `expand_branches` initially, expands 2 branches to 3, overrides `simulate#1.gain` to 0.5, and leaves the other branch unresolved.
- The browser side is a hand walkthrough, so this bar is only as repeatable as that check.
- A UI or engine change that breaks one of these numbers is not accepted.
