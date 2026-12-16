---
id: CP-080
type: capability
title: Bound nested sub-workflow policy and fan-out
summary: Retry and wall-budget policy on a reused sub-workflow covers its subtree, and fan-out inside it works at one worker and is built in the parent for process workers
date: 2026-12-15
status: current
---

# Bound nested sub-workflow policy and fan-out

## Purpose

The team applying retry, timeout, or fan-out policy to a reused sub-workflow uses this capability
to cover its whole subtree and know the worker boundary; without it, nested policy repeats per
inner step or fan-out fails at one worker.

---

Retry and wall-budget policy on a reused sub-workflow covers its whole subtree, and fan-out from
inside it works even at a concurrency limit of one. The request is to apply retry and wall-budget
policy once for the whole sub-workflow and let it fan out; the goal is that policy without
repeating it per inner step, while fan-out keeps working.

1. A retry re-runs the subtree as a new attempt of the sub-workflow, a timeout drops late records
   from the abandoned subtree, and a failure is recorded once for the sub-workflow and once for
   the failing child.
2. Fan-out from a reused sub-workflow works at a concurrency limit of one; work that must move to
   another core cannot itself start nested work, so that fan-out has to be started in the parent.

**Evidence.** `packages/flow/tests/test_nested.py:18` covers a reused sub-workflow fanning out at
a concurrency limit of one, sub-workflow retry, timeout, and failure;
`packages/flow/tests/test_node.py:15` covers step policy and defaults;
`packages/flow/tests/test_run.py:303` covers defaults across a nested tree;
`packages/flow/tests/test_process_pool.py:195` covers `test_submit_and_run_inside_process_worker_are_rejected`.

The composition capability is (Compose nodes — a node inside a node) `CP-030`; byte stability of
nested fan-out is (Keep a run log byte-stable for reference storage) `CP-029`. Work that must move
to another core cannot itself start nested work; that fan-out is built in the parent. A timeout
may discard the abandoned subtree's records.
