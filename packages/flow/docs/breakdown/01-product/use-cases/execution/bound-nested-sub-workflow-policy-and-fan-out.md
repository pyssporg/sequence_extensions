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

The team applying retry, timeout, or fan-out policy to a reused sub-workflow uses this capability to cover its whole subtree and know the worker boundary; without it, nested policy repeats per inner step or fan-out fails at one worker.

---

Retry and wall-budget policy set on a reused sub-workflow covers its whole
subtree, and fan-out started from inside that sub-workflow works even at a
concurrency limit of one.

**The request** is "apply retry and wall-budget policy once for the whole
sub-workflow, and let the sub-workflow fan out."

**The goal** is to get retry and wall-budget policy for the whole sub-workflow
without repeating it on each inner step, and to keep fan-out working from inside
the reused sub-workflow.

**The observable outcome** is that a retry re-runs the subtree as a new attempt
of the sub-workflow, a timeout drops late records from the abandoned subtree,
a failure is recorded once for the sub-workflow and once for the failing child,
and fan-out from the reused sub-workflow works at a concurrency limit of one.

1. Retry and wall-budget policy on a reused sub-workflow covers its whole
   subtree: a retry re-runs the subtree as a new attempt of the sub-workflow, a
   timeout drops late records from the abandoned subtree, and a failure is
   recorded once for the sub-workflow and once for the failing child.
2. Fan-out from a reused sub-workflow works even at a concurrency limit of one;
   work that must move to another core cannot itself start nested work, so that
   fan-out has to be started in the parent.

**The evidence** is `packages/flow/tests/test_nested.py` — a reused sub-workflow
fanning out at a concurrency limit of one, sub-workflow retry, timeout, and
failure; `packages/flow/tests/test_node.py` — step policy and defaults;
`packages/flow/tests/test_run.py` — defaults across a nested tree;
`packages/flow/tests/test_process_pool.py:195` — the test
`test_submit_and_run_inside_process_worker_are_rejected`.

**Where it fits.** The composition capability is (Compose nodes — a node inside a node) `CP-030`; byte stability of nested fan-out is (Keep a run log byte-stable for reference storage) `CP-029`.

**Where it strains.** Work that must move to another core cannot itself start
nested work; that fan-out is built in the parent. A timeout may discard the
abandoned subtree's records.
