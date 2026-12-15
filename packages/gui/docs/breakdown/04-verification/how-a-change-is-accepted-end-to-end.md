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

- Evaluate returns schema `flow-plan/3` with no `root` key, no options block, 3 nodes (each with `auto_resolve`), 2 edges, and 2 root parameters.
- The shipped sample returns count 10, max error `0.053742`, and `passed: true` with status ok.
- The same plan renders the `prepare_data → simulate → postprocess` chain, the log streams to done, and the console has no JS errors.
- `test_examples.py` plans and runs the shipped sample, and the integration API tests check a real-worker evaluate.
- The browser side is a hand walkthrough, so this bar is only as repeatable as that check.
- A UI or engine change that breaks one of these numbers is not accepted.
